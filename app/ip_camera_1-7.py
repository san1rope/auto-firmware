import asyncio
import sys
import traceback

from aiohttp import ClientSession, ClientError
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

from flash_camera import flash_camera_1_7


async def accept_dialog(dialog):
    await dialog.accept()


async def main():
    async with ClientSession() as session:
        while True:
            try:
                async with session.get(url="http://192.168.1.10/", ssl=False, timeout=30) as response:
                    if response.status == 200:
                        print("Стара адмінка запустилась!")
                        break

            except (asyncio.TimeoutError, asyncio.CancelledError, ClientError):
                print("192.168.4.10 - не відповідає")

            await asyncio.sleep(1)

    await flash_camera_1_7()

    async with Stealth().use_async(async_playwright()) as p:
        browser = await p.chromium.launch(headless=False, args=["--ignore-certificate-errors"])
        context = await browser.new_context(
            locale="uk-UA",
            viewport={"width": 1366, "height": 768},
            ignore_https_errors=True,
            http_credentials={"username": "root", "password": "12345"}
        )
        page = await context.new_page()

        await page.goto("http://192.168.1.10/cgi-bin/fw-interface.cgi")

        # username_input = page.locator("input#ui_username")
        # await username_input.wait_for(state="visible", timeout=15000)
        # await username_input.click()
        # await username_input.fill("root")

        password_input = page.locator("input#password_default")
        await password_input.wait_for(state="visible", timeout=15000)
        await password_input.fill("12345")

        password_confirm_input = page.locator("input#password_confirm")
        await password_confirm_input.fill("12345")

        save_button = page.locator("input.btn.btn-primary")
        await save_button.first.click()
        await asyncio.sleep(2)

        await page.goto("http://192.168.1.10/cgi-bin/texteditor.cgi?f=/etc/majestic.yaml")

        config_textarea = page.locator("textarea#editor_text")
        await config_textarea.wait_for(state="visible", timeout=15000)
        await config_textarea.fill("""
system:
  webPort: 80
  httpsPort: 443
  logLevel: debug
  unsafe: true
  buffer: 1024
  plugins: false
  telemetry: false
  staticDir: /var/www
isp:
  antiFlicker: disabled
  iqServer: false
  pad: 0
  sensorConfig: /etc/sensors/imx335.bin
  slowShutter: disabled
  exposure: 30
  flipH: false
  flipV: false
image:
  mirror: false
  flip: false
  contrast: 50
  hue: 50
  saturation: 50
  luminance: 50
  rotate: 0
video0:
  codec: h265
  fps: 30
  bitrate: 600
  rcMode: vbr
  profile: base
  crop: []
  enabled: true
  gopSize: "17"
  sliceUnits: 0
  svct: false
  size: 1280x720
  minQp: 12
  maxQp: 48
  qpDelta: -4
  ipProp: 5
video1:
  codec: h265
  fps: 30
  bitrate: 300
  rcMode: cbr
  profile: base
  crop: []
  size: 640x480
  enabled: true
  svct: false
  gopSize: "1"
  minQp: 12
  maxQp: 48
  qpDelta: -4
  ipProp: 5
jpeg:
  enabled: true
  qfactor: 90
  fps: 5
  osd: false
  rtsp: false
  size: 1280x960
osd:
  enabled: false
  font: /usr/share/fonts/truetype/UbuntuMono-Regular.ttf
  template: "%d.%m.%Y %H:%M:%S"
  size: "1"
  posX: 16
  posY: 16
  privacyMasks: []
audio:
  enabled: true
  volume: 75
  srate: "8000"
  codec: alaw
  outputEnabled: true
  outputVolume: 85
  speakerPinInvert: false
  jitterBufferMs: 0
  speakerPin: 43
rtsp:
  enabled: true
  port: 554
  backchannel: true
  audioCodec: alaw
sip:
  enabled: false
  server: ""
  port: 5060
  username: ""
  password: ""
  localUri: ""
  callTarget: ""
  localIp: ""
  localPort: 5060
  doRegister: true
  registerExpires: 3600
  buttonActiveLow: true
  rtpPortHint: 5004
nightMode:
  colorToGray: true
  irCutSingleInvert: false
  lightMonitor: true
  lightSensorInvert: false
  monitorDelay: 20
  irCutPin1: 80
  irCutPin2: 81
  backlightPin: 9
  lightSensorPin: 13
  minThreshold: 2000
  maxThreshold: 8000
  irSensorInvert: false
motionDetect:
  enabled: false
  visualize: false
  debug: false
  roi: []
  sensitivity: 3
records:
  enabled: false
  path: "/mnt/mmcblk0p1/%F"
  split: 20
  maxUsage: 95
  substream: false
  audioCodec: ""
outgoing:
  enabled: false
  naluSize: 1200
  substream: false
watchdog:
  enabled: false
  timeout: 25
hls:
  enabled: false
onvif:
  enabled: true
  username: root
  password: ""
ipeye:
  enabled: false
netip:
  enabled: false
  snapshots: false
  ignoreSetTime: false
fpv:
  roiRect: []
""")
        save_config_button = page.locator("input.btn.btn-primary")
        await save_config_button.click()

        success_label = page.locator("div.alert-success")
        await success_label.wait_for(state="visible", timeout=15000)

        await page.goto("http://192.168.1.10/netlinkview.html")
        network_tab = page.locator('a[onclick="nav(\'network\', this)"]')
        await network_tab.wait_for(state="visible", timeout=15000)
        await network_tab.click()

        network_mode_selector = page.locator("select#net-mode")
        await network_mode_selector.wait_for(state="visible", timeout=15000)
        await network_mode_selector.select_option(value="static")

        ip_address_input = page.locator("input#static-ip")
        await ip_address_input.wait_for(state="visible", timeout=15000)
        await ip_address_input.fill("192.168.1.10")

        mask_input = page.locator("input#static-mask")
        await mask_input.fill("255.255.255.0")

        gateway_input = page.locator("input#static-gateway")
        await gateway_input.fill("192.168.1.1")

        dns_input = page.locator("input#static-dns")
        await dns_input.fill("8.8.8.8")

        mtu_input = page.locator("input#net-mtu")
        await mtu_input.fill("1280")
        save_network_config_button = page.locator('button[onclick="saveNetwork()"]')
        await save_network_config_button.click()
        await asyncio.sleep(5)
        input("continue: ")
        system_tab = page.locator('a[onclick="nav(\'system\', this)]')
        await system_tab.click()
        input("continue: ")
        reboot_button = page.locator('button[onclick="rebootCamera()"]')
        await reboot_button.wait_for(state="visible", timeout=15000)

        try:
            page.once("dialog", accept_dialog)

        except Exception:
            print(traceback.format_exc())

        await reboot_button.click()

        input("enter to continue: ")

        async with ClientSession() as session:
            while True:
                try:
                    async with session.get(url="http://192.168.1.10/", ssl=False, timeout=30) as response:
                        if response.status == 200:
                            print("адмінка запустилась!")
                            break

                except (asyncio.TimeoutError, asyncio.CancelledError, ClientError):
                    print("192.168.4.10 - не відповідає")

                await asyncio.sleep(1)

        await page.goto("http://192.168.1.10/")

        input("enter to exit: ")


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
