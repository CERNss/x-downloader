import asyncio
import os

from playwright.async_api import async_playwright
from playwright_stealth import Stealth

from x_utils import is_session_valid

USER_DATA_DIR = "cache/my_chrome_profile"
AUTH_FILE = "cache/auth/auth.json"


async def run_manual_login(user_data_dir: str = USER_DATA_DIR, auth_file: str = AUTH_FILE):
    if not os.path.exists(user_data_dir):
        os.makedirs(user_data_dir)

    async with Stealth().use_async(async_playwright()) as p:
        # Must use `headless=False`, otherwise you won't see the browser window.
        device = p.devices["Desktop Chrome"]
        device['viewport'] = {
            'width': 1280,
            'height': 960
        }

        context = await p.chromium.launch_persistent_context(
            user_data_dir=user_data_dir,
            headless=False,
            args=[
                '--start-maximized',  # Maximize on startup
                '--disable-infobars',  # Disable Information Bar
            ]
        )

        js = """
                Object.defineProperty(navigator, 'webdriver', {
                  get: () => false,
                });
                """
        await context.add_init_script(js)
        page = context.pages[0]

        await page.goto("https://x.com/home")
        try:
            await page.wait_for_selector(
                'div[data-testid="primaryColumn"]',
                state='visible',
                timeout=300000  # 5分钟超时，给予用户足够的登录时间
            )

            await context.storage_state(path=auth_file)
            await page.wait_for_event('close', timeout=5000)
            await context.close()

        except Exception as e:
            print(f"\nError: {e}")


async def validation():
    if is_session_valid(AUTH_FILE):
        print("\n结论: 当前会话有效，可以继续执行后续任务。")
    else:
        print("\n结论: 当前会话无效或不存在，需要用户干预。")
        await run_manual_login(USER_DATA_DIR, AUTH_FILE)
        print("\n--- 正在对新生成的会话进行最终验证 ---")
        if is_session_valid(AUTH_FILE):
            print("新会话已验证成功！")
        else:
            print("警告：手动登录流程结束后，会话文件仍然无效或未正确生成。")


if __name__ == "__main__":
    asyncio.run(validation())
