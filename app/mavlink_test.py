import ipaddress
import math
import os
import statistics
import sys
import time
from typing import Optional

os.environ.setdefault("MAVLINK20", "1")

import dronecan
from dronecan.app.node_monitor import NodeMonitor
from dronecan.driver.common import AbstractDriver, CANFrame
from dronecan.node import Node
from dronecan.transport import TransferError
from pymavlink import mavutil

MAVLINK_PORT = 14550
CONNECTION = f"udpin:0.0.0.0:{MAVLINK_PORT}"
BAUDRATE = 115200

DEVICE_IP = None

LAN_SUBNET = "192.168.4.0/24"
LAN_DEVICE_IP = "192.168.4.1"
WAN_WAIT = 60
AUTO_SEARCH_TIME = 20
SOURCE_OBSERVE = 2.5

CAN_BUS = 1
EXPECTED_NODE_IDS = {10, 2}
LOCAL_NODE_ID = 127
CAN_MIN_LISTEN = 3
CAN_MAX_LISTEN = 15

SERVOS = range(5, 13)
RELAYS = range(1, 6)
SERVO_LOW = 1100
SERVO_HIGH = 1900
TOGGLE_STEP = 0.2
PAUSE_BETWEEN_CHANNELS = 0.3

GYRO_STILL_TIME = 2.0
GYRO_STILL_MAX_DPS = 10
GYRO_STILL_TIMEOUT = 15
GYRO_SHAKE_DPS = 30
GYRO_SHAKE_SAMPLES = 3
GYRO_TIMEOUT = 600
GYRO_RATE_HZ = 25


class MavlinkCANDriver(AbstractDriver):
    def __init__(self, master, bus: int):
        super().__init__()
        self.master = master
        self.bus = bus
        self.last_enable = 0.0
        self.last_data = {}
        self.duplicates = 0
        self._forward(bus)

    def _forward(self, bus: int) -> None:
        self.master.mav.command_long_send(
            self.master.target_system, self.master.target_component,
            mavutil.mavlink.MAV_CMD_CAN_FORWARD, 0, bus, 0, 0, 0, 0, 0, 0)
        self.last_enable = time.monotonic()

    def send_frame(self, frame):
        self._tx_hook(frame)
        can_id = frame.id | (1 << 31 if frame.extended else 0)
        data = bytes(frame.data)
        if frame.canfd:
            self.master.mav.canfd_frame_send(self.master.target_system, self.master.target_component,
                                             self.bus - 1, len(data), can_id, data + bytes(64 - len(data)))
        else:
            self.master.mav.can_frame_send(self.master.target_system, self.master.target_component,
                                           self.bus - 1, len(data), can_id, data + bytes(8 - len(data)))

    def receive(self, timeout=None):
        if time.monotonic() - self.last_enable > 1:
            self._forward(self.bus)
        m = self.master.recv_match(type=["CAN_FRAME", "CANFD_FRAME"],
                                   blocking=bool(timeout), timeout=timeout or 0)
        if m is None:
            return None
        frame = CANFrame(m.id & 0x1FFFFFFF, bytearray(m.data[:m.len]), bool(m.id & (1 << 31)),
                         canfd=m.get_type() == "CANFD_FRAME")

        data = bytes(frame.data)
        if self.last_data.get(frame.id) == data:
            self.duplicates += 1
            return None
        self.last_data[frame.id] = data
        if len(self.last_data) > 4096:
            self.last_data.clear()

        self._rx_hook(frame)
        return frame

    def close(self):
        self._forward(0)


def read_can_nodes(master, bus: int = 1, expected_ids: set | None = None) -> tuple[list[dict], dict]:
    node_info = dronecan.uavcan.protocol.GetNodeInfo.Response()
    node_info.name = "python.fc_test"

    driver = MavlinkCANDriver(master, bus)
    node = Node(driver, node_id=LOCAL_NODE_ID, node_info=node_info)
    monitor = NodeMonitor(node)
    broken = 0

    start = time.monotonic()
    try:
        while time.monotonic() - start < CAN_MAX_LISTEN:
            try:
                node.spin(0.5)
            except TransferError:

                broken += 1
                continue
            found = set(monitor.get_all_node_id()) - {LOCAL_NODE_ID}
            if (
                    expected_ids
                    and time.monotonic() - start >= CAN_MIN_LISTEN
                    and expected_ids <= found
                    and monitor.are_all_nodes_discovered()
            ):
                break

        rows = []
        for nid in sorted(monitor.get_all_node_id()):
            if nid == LOCAL_NODE_ID:
                continue
            try:
                entry = monitor.get(nid)
            except KeyError:
                continue
            rows.append(_entry_to_row(entry))
        return rows, {"broken": broken, "duplicates": driver.duplicates}
    finally:
        monitor.close()
        node.close()


def _entry_to_row(entry) -> dict:
    status = entry.status
    info = entry.info
    row = {
        "id": entry.node_id,
        "name": "?",
        "mode": dronecan.value_to_constant_name(status, "mode"),
        "health": dronecan.value_to_constant_name(status, "health"),
        "uptime": status.uptime_sec,
        "sw": "?",
        "hw": "?",
    }
    if info is not None:
        sw = info.software_version
        row["name"] = info.name.decode()
        row["sw"] = f"{sw.major}.{sw.minor}"
        if sw.optional_field_flags & 1:
            row["sw"] += f" ({sw.vcs_commit:08x})"
        row["hw"] = f"{info.hardware_version.major}.{info.hardware_version.minor}"
    return row


def print_can_table(rows: list[dict]) -> None:
    header = f"{'ID':>4}  {'Name':<32} {'Mode':<14} {'Health':<9} {'Uptime':>8}  {'SW':<18} HW"
    print(header)
    print("-" * len(header))
    for r in rows:
        print(f"{r['id']:>4}  {r['name']:<32} {r['mode']:<14} {r['health']:<9} "
              f"{r['uptime']:>7}s  {r['sw']:<18} {r['hw']}")


def check_can(master) -> bool:
    print(f"=== DroneCAN: шина CAN{CAN_BUS}, очікуються вузли {sorted(EXPECTED_NODE_IDS)}")
    rows, stats = read_can_nodes(master, CAN_BUS, EXPECTED_NODE_IDS)

    if rows:
        print_can_table(rows)
    else:
        print("Жодного вузла не знайдено.")
    if stats["duplicates"]:
        print(f"(відкинуто кадрів-дублікатів: {stats['duplicates']})")
    if stats["broken"]:
        print(f"(пропущено пошкоджених CAN-повідомлень: {stats['broken']} - "
              "схоже, по Wi-Fi губляться пакети)")

    for r in rows:
        if r["health"] != "OK" or r["mode"] != "OPERATIONAL":
            print(f"Увага: вузол {r['id']} ({r['name']}) - {r['mode']} / {r['health']}")

    found = {r["id"] for r in rows}
    missing = EXPECTED_NODE_IDS - found
    extra = found - EXPECTED_NODE_IDS
    if missing:
        print(f"Немає вузлів: {sorted(missing)}")
    if extra:
        print(f"Зайві вузли: {sorted(extra)}")

    ok = not missing and not extra
    print("CAN: OK" if ok else "CAN: FAIL")
    return ok


class WrongLinkError(ConnectionError):
    """MAVLink прийшов не тим шляхом або незрозуміло, від якого пристрою."""


def _in_lan(ip: str) -> bool:
    return bool(LAN_SUBNET) and ipaddress.ip_address(ip) in ipaddress.ip_network(LAN_SUBNET)


def _not_lan(ip: str) -> bool:
    return not _in_lan(ip)


def _open(connection: str):
    try:
        master = mavutil.mavlink_connection(
            connection, baud=BAUDRATE,
            source_system=255, source_component=mavutil.mavlink.MAV_COMP_ID_MISSIONPLANNER,
        )
    except OSError as e:
        raise ConnectionError(f"Не вдалося відкрити {connection}: {e}") from e
    master.is_udp = isinstance(master, mavutil.mavudp)
    if master.is_udp:
        _install_udp_filter(master)
    return master


def _install_udp_filter(master) -> None:
    master.accept = lambda ip: True
    master.seen = {}
    master.last_src = None
    sock = master.port

    def recv(n=None):
        try:
            data, addr = sock.recvfrom(65535)
        except (BlockingIOError, InterruptedError):
            return ""
        except ConnectionResetError:
            return ""
        master.seen[addr[0]] = addr
        if not master.accept(addr[0]):
            return ""
        master.last_src = addr
        return data

    master.recv = recv


def _lock_to(master, addr) -> None:
    master.accept = lambda ip, only=addr[0]: ip == only
    master.udp_server = False
    master.destination_addr = addr
    master.resolved_destination_addr = addr[0]


def _send_to(master, addr, msg) -> None:
    try:
        master.port.sendto(msg.pack(master.mav), addr)
    except OSError:
        pass


def _poke(master, ip: str) -> None:
    _send_to(master, (ip, MAVLINK_PORT), master.mav.heartbeat_encode(
        mavutil.mavlink.MAV_TYPE_GCS, mavutil.mavlink.MAV_AUTOPILOT_INVALID, 0, 0, 0))


def connect_mavlink(connection: str, timeout: float, accept=None, poke_ip: str | None = None,
                    single_source: bool = False):
    master = _open(connection)
    udp = master.is_udp
    if udp and accept:
        master.accept = accept

    start = time.monotonic()
    last_poke = 0.0
    found = found_src = None
    found_at = 0.0
    observe = SOURCE_OBSERVE if (udp and single_source) else 0
    try:
        while time.monotonic() - start < timeout + observe:
            if (udp and poke_ip and master.udp_server and poke_ip not in master.seen
                    and time.monotonic() - start > 2 and time.monotonic() - last_poke >= 1):
                _poke(master, poke_ip)
                last_poke = time.monotonic()

            hb = master.recv_match(type="HEARTBEAT", blocking=True, timeout=1)

            if found is None and hb and hb.autopilot != mavutil.mavlink.MAV_AUTOPILOT_INVALID:
                found, found_at = hb, time.monotonic()
                found_src = master.last_src if udp else None

            if found is None:
                if time.monotonic() - start >= timeout:
                    break
                continue

            if udp and single_source:
                others = sorted(ip for ip in master.seen if master.accept(ip) and ip != found_src[0])
                if others:
                    raise WrongLinkError(
                        f"MAVLink приходить з кількох адрес ({', '.join([found_src[0]] + others)}). "
                        "Вкажи WAN IP пристрою (python mavlink_test.py <IP>) або запусти python mavlink_test.py auto")
                if time.monotonic() - found_at < observe:
                    continue

            if udp and found_src:
                _lock_to(master, found_src)
            master.target_system = found.get_srcSystem()
            master.target_component = found.get_srcComponent()
            master.source_ip = found_src[0] if found_src else None
            master.ignored = sorted(ip for ip in getattr(master, "seen", {})
                                    if ip != master.source_ip and not _in_lan(ip))
            return master
    except BaseException:
        master.close()
        raise

    master.close()
    raise ConnectionError(f"Немає heartbeat від контролера на {connection} за {timeout:.0f} с.")


AUTOPILOT_VERSION_ID = mavutil.mavlink.MAVLINK_MSG_ID_AUTOPILOT_VERSION


def _uid_of(msg):
    uid2 = bytes(getattr(msg, "uid2", b"") or b"")
    if not msg.uid and not any(uid2):
        return None
    return msg.uid, uid2


def _uid_text(uid) -> str:
    return uid[1].rstrip(b"\0").hex().upper() or f"{uid[0]:016X}"


def _request_version(master, addr=None, sysid=None, compid=None, attempt: int = 0) -> None:
    if attempt % 2 == 0:
        cmd, p1 = mavutil.mavlink.MAV_CMD_REQUEST_MESSAGE, AUTOPILOT_VERSION_ID
    else:
        cmd, p1 = mavutil.mavlink.MAV_CMD_REQUEST_AUTOPILOT_CAPABILITIES, 1
    ts = master.target_system if sysid is None else sysid
    tc = master.target_component if compid is None else compid
    msg = master.mav.command_long_encode(ts, tc, cmd, 0, p1, 0, 0, 0, 0, 0, 0)
    if addr is None:
        master.mav.send(msg)
    else:
        _send_to(master, addr, msg)


def _drain(master) -> None:
    for _ in range(10000):
        if master.recv_match(blocking=False) is None:
            break


def _wait_uid(master, timeout: float):
    m = master.recv_match(type="AUTOPILOT_VERSION", blocking=True, timeout=timeout)
    return _uid_of(m) if m else None


def find_wan_ip_auto() -> str:
    print(f"=== Пошук WAN IP: зв'язок з пристроєм через LAN ({LAN_DEVICE_IP})...")
    try:
        lan = connect_mavlink(CONNECTION, timeout=WAN_WAIT, accept=_in_lan, poke_ip=LAN_DEVICE_IP,
                              single_source=True)
    except WrongLinkError:
        raise
    except ConnectionError as e:
        raise ConnectionError(f"Немає MAVLink від пристрою через LAN за {WAN_WAIT} с - "
                              "LAN-кабель від ноута підключений до пристрою?") from e
    try:
        uid = None
        for attempt in range(6):
            _request_version(lan, attempt=attempt)
            uid = _wait_uid(lan, 1.5)
            if uid:
                break
    finally:
        lan.close()
    if not uid:
        raise ConnectionError("Контролер не повідомив ID плати (AUTOPILOT_VERSION) через LAN.")
    print(f"ID плати: {_uid_text(uid)}")

    print(f"Шукаю пристрій з цим ID у WAN (до {AUTO_SEARCH_TIME} с)...")
    wan = _open(CONNECTION)
    try:
        if wan.is_udp:
            wan.accept = _not_lan
        ip = _search_uid(wan, uid)
    finally:
        wan.close()
    if not ip:
        raise ConnectionError("У WAN не знайдено пристрою з таким ID. Перевір, що WAN-кабель пристрою "
                              "в світчі і ноут у тій самій мережі по Wi-Fi.")
    return ip


def _search_uid(master, uid):
    fcs = {}
    asked = {}
    rounds = {}
    end = time.monotonic() + AUTO_SEARCH_TIME
    while time.monotonic() < end:
        m = master.recv_match(type=["HEARTBEAT", "AUTOPILOT_VERSION"], blocking=True, timeout=0.3)
        src = master.last_src
        if m is not None and src is not None:
            if m.get_type() == "HEARTBEAT":
                if m.autopilot != mavutil.mavlink.MAV_AUTOPILOT_INVALID:
                    fcs[src] = (m.get_srcSystem(), m.get_srcComponent())
            elif _uid_of(m) == uid and src in fcs and _confirm(master, src, fcs[src], uid):
                return src[0]

        for addr, (sysid, compid) in list(fcs.items()):
            if time.monotonic() - asked.get(addr, 0) >= 2:
                _request_version(master, addr, sysid, compid, attempt=rounds.get(addr, 0))
                rounds[addr] = rounds.get(addr, 0) + 1
                asked[addr] = time.monotonic()
    return None


def _confirm(master, addr, ids, uid) -> bool:
    previous = master.accept
    master.accept = lambda ip, only=addr[0]: ip == only
    try:
        _drain(master)
        for attempt in range(4):
            _request_version(master, addr, *ids, attempt=attempt)
            if _wait_uid(master, 1.5) == uid:
                return True
        return False
    finally:
        master.accept = previous


def send_command(master, command: int, *params: float, timeout: float = 1.5, retries: int = 3) -> bool:
    params = list(params) + [0] * (7 - len(params))
    for attempt in range(retries):
        master.mav.command_long_send(
            master.target_system, master.target_component, command, attempt, *params)
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            msg = master.recv_match(type=["COMMAND_ACK", "STATUSTEXT"], blocking=True,
                                    timeout=deadline - time.monotonic())
            if msg is None:
                break
            if msg.get_type() == "STATUSTEXT":
                print(f"      контролер: {msg.text}")
                continue
            if msg.command == command:
                if msg.result != mavutil.mavlink.MAV_RESULT_ACCEPTED:
                    result = mavutil.mavlink.enums["MAV_RESULT"][msg.result].name
                    print(f"      відмова: {result}")
                return msg.result == mavutil.mavlink.MAV_RESULT_ACCEPTED
    print("      немає відповіді від контролера")
    return False


def set_servo(master, servo: int, pwm: int) -> bool:
    return send_command(master, mavutil.mavlink.MAV_CMD_DO_SET_SERVO, servo, pwm)


def set_relay(master, relay_index: int, on: bool) -> bool:
    return send_command(master, mavutil.mavlink.MAV_CMD_DO_SET_RELAY, relay_index, 1 if on else 0)


def toggle_servo(master, servo: int) -> bool:
    ok = set_servo(master, servo, SERVO_LOW)
    time.sleep(TOGGLE_STEP)
    ok &= set_servo(master, servo, SERVO_HIGH)
    time.sleep(TOGGLE_STEP)
    ok &= set_servo(master, servo, SERVO_LOW)
    return ok


def toggle_relay(master, relay: int) -> bool:
    idx = relay - 1
    ok = set_relay(master, idx, False)
    time.sleep(TOGGLE_STEP)
    ok &= set_relay(master, idx, True)
    time.sleep(TOGGLE_STEP)
    ok &= set_relay(master, idx, False)
    return ok


IMU_MESSAGES = {"RAW_IMU": "IMU1", "SCALED_IMU2": "IMU2", "SCALED_IMU3": "IMU3"}


def _set_message_rate(master, msg_name: str, hz: float) -> None:
    """Просить контролер слати повідомлення з заданою частотою (0 - повернути стандартну)."""
    msg_id = getattr(mavutil.mavlink, "MAVLINK_MSG_ID_" + msg_name)
    interval_us = 1e6 / hz if hz > 0 else 0
    master.mav.command_long_send(
        master.target_system, master.target_component,
        mavutil.mavlink.MAV_CMD_SET_MESSAGE_INTERVAL, 0, msg_id, interval_us, 0, 0, 0, 0, 0)


def _gyro_dps(msg) -> float:
    rad_s = math.sqrt(msg.xgyro ** 2 + msg.ygyro ** 2 + msg.zgyro ** 2) / 1000
    return math.degrees(rad_s)


def check_gyro(master) -> bool:
    print("\n=== Гіроскоп")
    for name in IMU_MESSAGES:
        _set_message_rate(master, name, GYRO_RATE_HZ)
    _set_message_rate(master, "SYS_STATUS", 2)
    try:
        return _gyro_test(master)
    finally:
        for name in IMU_MESSAGES:
            _set_message_rate(master, name, 0)
        _set_message_rate(master, "SYS_STATUS", 0)


def _gyro_test(master) -> bool:
    samples: dict[str, list] = {}
    sys_status = None

    def poll(duration: float) -> None:
        nonlocal sys_status
        end = time.monotonic() + duration
        while (left := end - time.monotonic()) > 0:
            msg = master.recv_match(type=[*IMU_MESSAGES, "SYS_STATUS"], blocking=True, timeout=left)
            if msg is None:
                return
            if msg.get_type() == "SYS_STATUS":
                sys_status = msg
            else:
                samples.setdefault(IMU_MESSAGES[msg.get_type()], []).append(
                    (time.monotonic(), _gyro_dps(msg)))

    print(f"  Не чіпай корпус {GYRO_STILL_TIME:.0f} с...")
    start = time.monotonic()
    medians: dict[str, float] = {}
    still_ok = False
    while time.monotonic() - start < GYRO_STILL_TIMEOUT:
        poll(0.25)
        elapsed = time.monotonic() - start
        if not samples:
            if elapsed > 3:
                print("  FAIL: контролер не надсилає дані гіроскопа")
                return False
            continue
        if elapsed < GYRO_STILL_TIME:
            continue
        now = time.monotonic()
        medians = {
            imu: statistics.median([d for t, d in s if now - t <= GYRO_STILL_TIME] or [0])
            for imu, s in samples.items()
        }
        if all(m <= GYRO_STILL_MAX_DPS for m in medians.values()):
            still_ok = True
            break

    print("  У спокої: " + ", ".join(f"{imu} {m:.1f} °/с" for imu, m in sorted(medians.items())))
    if not still_ok:
        print(f"  FAIL: корпус не заспокоївся або гіроскоп показує рух у спокої "
              f"(більше {GYRO_STILL_MAX_DPS} °/с)")
        return False

    if sys_status is not None:
        bit = mavutil.mavlink.MAV_SYS_STATUS_SENSOR_3D_GYRO
        enabled = sys_status.onboard_control_sensors_enabled & bit
        healthy = sys_status.onboard_control_sensors_health & bit
        if enabled and not healthy:
            print("  FAIL: контролер позначає гіроскоп як несправний")
            return False

    imus = sorted(samples)
    hits = {imu: 0 for imu in imus}
    peak = {imu: 0.0 for imu in imus}
    seen = {imu: len(samples[imu]) for imu in imus}

    print(f"  >>> Підніми й потруси корпус (чекаю до {GYRO_TIMEOUT} с)")
    start = time.monotonic()
    last_print = 0.0
    while time.monotonic() - start < GYRO_TIMEOUT:
        poll(0.1)
        for imu in imus:
            for _, dps in samples[imu][seen[imu]:]:
                peak[imu] = max(peak[imu], dps)
                if dps >= GYRO_SHAKE_DPS:
                    hits[imu] += 1
            seen[imu] = len(samples[imu])

        if time.monotonic() - last_print > 0.2:
            line = "   ".join(f"{imu}: {samples[imu][-1][1]:6.1f} °/с" for imu in imus)
            print(f"\r  {line}", end="", flush=True)
            last_print = time.monotonic()

        if all(hits[imu] >= GYRO_SHAKE_SAMPLES for imu in imus):
            break
    print()

    ok = True
    for imu in imus:
        moved = hits[imu] >= GYRO_SHAKE_SAMPLES
        print(f"  {imu}: максимум {peak[imu]:.0f} °/с - {'OK' if moved else 'FAIL (рух не зафіксовано)'}")
        ok = ok and moved
    return ok


def run_mavlink_checks(master) -> tuple[dict, dict, bool]:
    servo_results = {}
    print(f"=== Servo {SERVOS.start}..{SERVOS.stop - 1}: Toggle ({SERVO_LOW}/{SERVO_HIGH})")
    for s in SERVOS:
        print(f"  Servo {s}...")
        servo_results[s] = toggle_servo(master, s)
        print(f"  Servo {s}: {'OK' if servo_results[s] else 'FAIL'}")
        time.sleep(PAUSE_BETWEEN_CHANNELS)

    relay_results = {}
    print(f"\n=== Relay {RELAYS.start}..{RELAYS.stop - 1}: Toggle")
    for r in RELAYS:
        print(f"  Relay {r}...")
        relay_results[r] = toggle_relay(master, r)
        print(f"  Relay {r}: {'OK' if relay_results[r] else 'FAIL'}")
        time.sleep(PAUSE_BETWEEN_CHANNELS)

    gyro_ok = check_gyro(master)
    return servo_results, relay_results, gyro_ok


def run_test(wan_ip: Optional[str] = None):
    global DEVICE_IP
    auto = False

    if wan_ip:
        DEVICE_IP = wan_ip

    else:
        if len(sys.argv) > 1:
            if sys.argv[1].lower() == "auto":
                auto = True
            else:
                try:
                    DEVICE_IP = str(ipaddress.ip_address(sys.argv[1]))
                except ValueError:
                    print(f"Неправильна IP-адреса пристрою: {sys.argv[1]}")
                    return 2
                if _in_lan(DEVICE_IP):
                    print(f"{DEVICE_IP} - це LAN-адреса пристрою. Потрібна WAN IP з головної сторінки адмінки.")
                    return 2

    master = None
    try:
        print(f"Підключення: {CONNECTION}\n")
        if auto:
            DEVICE_IP = find_wan_ip_auto()
            print(f"Пристрій знайдено у WAN: {DEVICE_IP}\n")

        target = f" від {DEVICE_IP}" if DEVICE_IP else ""
        print(f"=== Зв'язок: чекаю MAVLink через WAN{target} (до {WAN_WAIT} с)...")
        if DEVICE_IP:
            master = connect_mavlink(CONNECTION, WAN_WAIT, accept=lambda ip: ip == DEVICE_IP, poke_ip=DEVICE_IP)
        else:
            master = connect_mavlink(CONNECTION, WAN_WAIT, accept=_not_lan, single_source=True)

        where = f" від {master.source_ip}" if master.source_ip else ""
        print(f"MAVLink{where}: OK (system {master.target_system}, component {master.target_component})")
        if master.ignored:
            print(f"Інші пристрої в мережі (ігноруються): {', '.join(master.ignored)}")
        print()

        can_ok = check_can(master)
        print()
        servo_results, relay_results, gyro_ok = run_mavlink_checks(master)
    except WrongLinkError as e:
        print(f"ПОМИЛКА: {e}")
        return 2
    except ConnectionError as e:
        print(f"ПОМИЛКА ПІДКЛЮЧЕННЯ: {e}")
        print("Перевір, що ноут у мережі з WAN пристрою, WAN-кабель пристрою в світчі, "
              "IP вказано правильно і Mission Planner закритий.")
        return 2
    finally:
        if master is not None:
            master.close()

    failed_servos = [s for s, ok in servo_results.items() if not ok]
    failed_relays = [r for r, ok in relay_results.items() if not ok]

    print("\n=== ПІДСУМОК")
    print(f"  CAN (вузли {sorted(EXPECTED_NODE_IDS)}): {'OK' if can_ok else 'FAIL'}")
    print(f"  Servo: {'OK' if not failed_servos else f'FAIL на {failed_servos}'}")
    print(f"  Relay: {'OK' if not failed_relays else f'FAIL на {failed_relays}'}")
    print(f"  Гіроскоп: {'OK' if gyro_ok else 'FAIL'}")

    all_ok = can_ok and not failed_servos and not failed_relays and gyro_ok
    print("\nВСЕ OK" if all_ok else "\nЄ ПОМИЛКИ")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(run_test())
