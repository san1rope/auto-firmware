import asyncio
from asyncio import CancelledError, TimeoutError
from pathlib import Path

from aiohttp import ClientSession, ClientError
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

CFG_FILE = Path(__file__).parent / "jarvis_config_3.json"
FIRMWARE_FILE = Path(__file__).parent / "Jarvis-V2.3.hex"


async def main():
    session = ClientSession()
    while True:
        try:
            async with session.get("https://192.168.4.1:8080/web-app/", ssl=False, timeout=15) as response:
                if response.status == 200:
                    print("Готове до налаштування!")
                    break

        except (TimeoutError, CancelledError, ClientError):
            print("192.168.4.1:8080 не відповідає!")

    async with Stealth().use_async(async_playwright()) as p:
        browser = await p.chromium.launch(headless=False, args=["--ignore-certificate-errors"])
        context = await browser.new_context(
            locale="uk-UA",
            viewport={"width": 1366, "height": 768},
            ignore_https_errors=True
        )
        page = await context.new_page()

        await page.goto("https://192.168.4.1:8080/web-app/firmware")

        login_input = page.locator("input#login-input-label")
        await login_input.wait_for(state="visible", timeout=15000)
        await login_input.fill("admin")

        password_input = page.locator("input#password-input-label")
        await password_input.wait_for(state="visible", timeout=15000)
        await password_input.fill("kbP8a#eFpW")

        login_btn = page.locator("button.btn-block")
        await login_btn.wait_for(state="visible", timeout=15000)
        await login_btn.click()

        settings_btn = page.locator("a#sidebar-factory")
        await settings_btn.wait_for(state="visible", timeout=15000)
        await settings_btn.click()

        secret_input = page.locator("input.form-control")
        await secret_input.first.wait_for(state="visible", timeout=15000)
        await secret_input.first.fill("c9b2f35d6c8c4c4b6aa7b59f2957d9f8c4")

        secret_btn = page.locator("button#factory-confirm-modal-update")
        await secret_btn.first.wait_for(state="visible", timeout=15000)
        await secret_btn.first.click()

        import_config_btn = page.locator("input#factory-config-file-input")
        await import_config_btn.wait_for(state="visible", timeout=15000)
        await import_config_btn.set_input_files(CFG_FILE)

        import_config_btn_confirm = page.locator("button.factory-config-file-update-button")
        await import_config_btn_confirm.wait_for(state="visible", timeout=15000)
        await import_config_btn_confirm.click()
        await asyncio.sleep(1)

        await page.goto("https://192.168.4.1:8080/web-app/firmware")

        firmware_upload_input = page.locator("input#controller-file-input")
        await firmware_upload_input.wait_for(state="visible", timeout=15000)
        await firmware_upload_input.set_input_files(FIRMWARE_FILE)

        firmware_upload_btn = page.locator("button.controller-fw-upgrade-button")
        await firmware_upload_btn.wait_for(state="visible", timeout=15000)
        await firmware_upload_btn.click()

        firmware_upload_btn_confirm = page.locator("button.btn-primary.text-uppercase")
        await firmware_upload_btn_confirm.wait_for(state="visible", timeout=15000)
        await firmware_upload_btn_confirm.click()

        modal = page.locator('#fw-success-modal[aria-modal="true"]')
        await modal.wait_for(timeout=300_000)
        print("Оновлення автопілота прошло успішно!")

        while True:
            try:
                async with session.get("http://192.168.4.101", ssl=False, timeout=15) as response:
                    if response.status == 200:
                        print("Готове до налаштування!")
                        break

            except (TimeoutError, CancelledError, ClientError):
                print("192.168.4.101 не відповідає!")

        await page.goto("http://192.168.4.101")

        mavrouter_tab_btn = page.locator("button#mavrouter-tab")
        await mavrouter_tab_btn.wait_for(state="visible", timeout=15000)
        await mavrouter_tab_btn.click()

        tcp_port_input = page.locator("input#mavrouter_tcp_server_port")
        await tcp_port_input.wait_for(state="visible", timeout=15000)
        await tcp_port_input.fill("5760")

        baudrate_input = page.locator("input#mavrouter_baudrate")
        await baudrate_input.fill("921600")

        udp_address_input = page.locator("input#mavrouter_udp_address")
        await udp_address_input.fill("192.168.88.48")

        udp_port = page.locator("input#mavrouter_udp_port")
        await udp_port.fill("14550")

        device_selector_refresh_btn = page.locator("button.btn.btn-outline-secondary")
        await device_selector_refresh_btn.last.click()

        device_selector = page.locator("select#mavrouter_device")
        await device_selector.select_option(value="/dev/ttyAMA2")

        udp_mode_selector = page.locator("select#mavrouter_udp_mode")
        await udp_mode_selector.select_option(value="MAVROUTER_UDP_MODE_NORMAL")

        button_save = page.locator("button#save-mavrouter-btn")
        await button_save.click()

        input("enter to exit: ")


if __name__ == "__main__":
    asyncio.run(main())
