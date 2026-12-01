"""
flash_camera.py — заміна flash-camera.ps1 на Python.

Копіює вміст папки files/ (NetVision WebUI) у корінь камери OpenIPC,
виправляє права на файли і (за бажанням) перезавантажує камеру.
Пароль вводити не треба, ключ хоста підтверджувати теж.

Залежності:
    pip install paramiko scp

Запуск:
    python flash_camera.py                  # камера 192.168.1.10
    python flash_camera.py 10 11            # кілька камер (останній октет або повний IP)
    python flash_camera.py 10 --reboot      # з перезавантаженням після заливки
    python flash_camera.py --files D:\\netvision\\files

Використання зі свого скрипта:
    from flash_camera import flash_camera, FlashError
    flash_camera("192.168.1.10")
"""

import argparse
import os
import sys
import time
from pathlib import Path

import paramiko
from scp import SCPClient, SCPException

DEFAULT_IP = "192.168.1.10"
DEFAULT_USER = "root"
DEFAULT_PASSWORD = "12345"

DEFAULT_FILES_DIR = Path(__file__).resolve().parent.parent / "files"

CHMOD_CMD = (
    r"find /var/www -name '*.cgi' -exec chmod +x {} \; && "
    r"find /usr/sbin -type f -exec chmod +x {} \; && "
    r"find /usr/share/openipc -name '*.sh' -exec chmod +x {} \; && "
    r"chmod +x /etc/init.d/*"
)


class FlashError(Exception):
    """Помилка на одному з кроків заливки."""


def resolve_ip(addr: str) -> str:
    if addr.isdigit() and len(addr) <= 3:
        return f"192.168.1.{addr}"

    return addr


def connect(ip: str, user: str, password: str, port: int = 22,
            attempts: int = 5, delay: float = 3.0) -> paramiko.SSHClient:
    last_error = None
    for attempt in range(1, attempts + 1):
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        try:
            client.connect(
                ip,
                port=port,
                username=user,
                password=password,
                look_for_keys=False,
                allow_agent=False,
                timeout=10,
                banner_timeout=15,
                auth_timeout=15,
            )
            return client

        except paramiko.AuthenticationException as e:
            client.close()
            raise FlashError(f"невірний логін/пароль для {user}@{ip}") from e

        except (paramiko.SSHException, OSError, EOFError) as e:
            client.close()
            last_error = e
            print(f"  SSH ще не відповідає (спроба {attempt}/{attempts}): {e}")
            if attempt < attempts:
                time.sleep(delay)

    raise FlashError(f"не вдалося підключитися до {ip}: {last_error}")


def _count_files(paths) -> int:
    total = 0
    for p in paths:
        if p.is_dir():
            for _, _, files in os.walk(p):
                total += len(files)

        else:
            total += 1

    return total


def upload_files(client: paramiko.SSHClient, files_dir: Path, remote_root: str = "/") -> None:
    items = sorted(files_dir.iterdir())
    if not items:
        raise FlashError(f"папка {files_dir} порожня")

    total = _count_files(items)
    done = 0

    def progress(filename, size, sent):
        nonlocal done
        if sent == size:
            done += 1
            print(f"\r      скопійовано файлів: {done}/{total}", end="", flush=True)

    try:
        with SCPClient(client.get_transport(), progress=progress, socket_timeout=30) as scp:
            scp.put([str(p) for p in items], remote_path=remote_root, recursive=True)

    except (SCPException, paramiko.SSHException, OSError) as e:
        print()
        raise FlashError(f"помилка копіювання: {e}") from e

    print()


def run(client: paramiko.SSHClient, command: str, timeout: float = 60):
    _, stdout, stderr = client.exec_command(command, timeout=timeout)
    out = stdout.read().decode(errors="replace")
    err = stderr.read().decode(errors="replace")
    code = stdout.channel.recv_exit_status()
    return code, out, err


def fix_permissions(client: paramiko.SSHClient) -> bool:
    code, _, err = run(client, CHMOD_CMD)
    if code != 0:
        print(f"  УВАГА: chmod завершився з кодом {code}: {err.strip()}")
        return False

    return True


def reboot(client: paramiko.SSHClient):
    try:
        client.exec_command("reboot -f", timeout=5)
    except (paramiko.SSHException, OSError, EOFError):
        pass


def flash_camera(ip: str = DEFAULT_IP, files_dir=DEFAULT_FILES_DIR, user: str = DEFAULT_USER,
                 password: str = DEFAULT_PASSWORD, do_reboot: bool = False):
    files_dir = Path(files_dir)
    if not files_dir.is_dir():
        raise FlashError(f"папку з файлами не знайдено: {files_dir}")

    print(f"  [1] Підключення до {user}@{ip}...")
    client = connect(ip, user, password)
    try:
        print(f"  [2] Копіювання файлів з {files_dir}...")
        upload_files(client, files_dir)

        print("  [3] Виправлення прав...")
        fix_permissions(client)

        if do_reboot:
            print("  [4] Перезавантаження камери...")
            reboot(client)
    finally:
        client.close()


async def flash_camera_1_7():
    parser = argparse.ArgumentParser(description="Заливка NetVision WebUI на камери OpenIPC")
    parser.add_argument("ip", nargs="*", default=[DEFAULT_IP],
                        help="IP камери або лише останній октет (за замовчуванням 192.168.1.10)")
    parser.add_argument("--files", type=Path, default=DEFAULT_FILES_DIR,
                        help=f"шлях до папки files (за замовчуванням {DEFAULT_FILES_DIR})")
    parser.add_argument("--user", default=DEFAULT_USER)
    parser.add_argument("--password", default=DEFAULT_PASSWORD)
    parser.add_argument("--reboot", action="store_true",
                        help="перезавантажити камеру після заливки")
    args = parser.parse_args()

    results = []
    for target in args.ip:
        ip = resolve_ip(target)
        print(f"\n----- Камера {ip} -----")
        try:
            flash_camera(ip, args.files, args.user, args.password, args.reboot)
            print("  Готово!")
            results.append((ip, "OK"))
        except FlashError as e:
            print(f"  ПОМИЛКА: {e}")
            results.append((ip, f"FAILED: {e}"))

    print("\n========== Підсумок ==========")
    for ip, status in results:
        print(f"  {ip:<16} {status}")

    print(0 if all(status == "OK" for _, status in results) else 1)


if __name__ == "__main__":
    flash_camera_1_7()
