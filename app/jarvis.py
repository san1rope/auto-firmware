import asyncio
import re
from pathlib import Path
from asyncio import CancelledError, TimeoutError

from aiohttp import ClientSession, ClientError
from playwright.async_api import async_playwright, expect
from playwright_stealth import Stealth

from mavlink_test import run_test

CFG_FILE = Path(__file__).parent / "data/jarvis_config_3.json"
FIRMWARE_FILE = Path(__file__).parent / "data/Jarvis-V2.3.hex"

async def read_status_field(page, label: str, pattern: str, timeout: float = 120_000) -> str:
    el = page.locator(".status-row", has_text=label).locator(".float-right")
    await expect(el).to_have_text(re.compile(pattern), timeout=timeout)
    return (await el.inner_text()).strip()


async def main():    
    serial = None

    print("Чекаю 192.168.4.1...")
    async with ClientSession() as session:
        while True:
            try:
                async with session.get("https://192.168.4.1:8080/web-app/", ssl=False, timeout=15) as response:
                    if response.status == 200:
                        print("Готове до налаштування!")
                        break

            except (TimeoutError, CancelledError, ClientError):
                print("192.168.4.1:8080 не відповідає!")
    
    await asyncio.sleep(20)
    async with Stealth().use_async(async_playwright()) as p:
        browser = await p.chromium.launch(headless=False, args=["--ignore-certificate-errors"])
        context = await browser.new_context(
            locale="uk-UA",
            viewport={"width": 1366, "height": 768},
            ignore_https_errors=True
        )
        page = await context.new_page()

        await page.goto("https://192.168.4.1:8080/web-app/login")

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

        serial = await read_status_field(page, "Серійний номер", r"^\s*\d+\s*$")
        if not serial:
            input("Не зміг отримать серійник. enter: ")

        else:
            print(f"Серійник: {serial}")

        # wan_ip = await read_status_field(page, "WAN IP", r"^\s*\d{1,3}(\.\d{1,3}){3}\s*$")
        # print("WAN IP:", wan_ip)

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
        await firmware_upload_btn.first.wait_for(state="visible", timeout=15000)
        await firmware_upload_btn.first.click()

        firmware_upload_btn_confirm = page.locator("button.btn-primary.text-uppercase")
        await firmware_upload_btn_confirm.wait_for(state="visible", timeout=15000)
        await firmware_upload_btn_confirm.click()

        modal = page.locator('#fw-success-modal[aria-modal="true"]')
        await modal.wait_for(timeout=300_000)
        print("Оновлення автопілота прошло успішно!")

    run_test()  # wan_ip=wan_ip)
    print(f"Серійник: {serial}")


if __name__ == "__main__":
    asyncio.run(main())
