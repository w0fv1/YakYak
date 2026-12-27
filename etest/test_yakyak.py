from datetime import datetime, timedelta, timezone
import shutil
import subprocess
import time
import unittest
import urllib.request

try:
    from playwright.sync_api import expect, sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None


BASE_URL = "http://127.0.0.1:4173/"


class YakYakE2ETest(unittest.TestCase):
    server: subprocess.Popen | None = None
    playwright = None
    browser = None

    @classmethod
    def setUpClass(cls):
        if sync_playwright is None:
            raise unittest.SkipTest("Install Playwright first: pip install playwright && playwright install chromium")

        pnpm = shutil.which("pnpm") or "pnpm"
        subprocess.run([pnpm, "build"], check=True)
        cls.server = subprocess.Popen(
            ["node", "node_modules/vite/bin/vite.js", "preview", "--host", "127.0.0.1", "--port", "4173", "--strictPort"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        deadline = time.time() + 20
        while time.time() < deadline:
            if cls.server.poll() is not None:
                raise RuntimeError("Preview server exited before becoming ready")
            try:
                with urllib.request.urlopen(BASE_URL, timeout=1) as response:
                    if response.status == 200:
                        break
            except OSError:
                time.sleep(0.2)
        else:
            cls.tearDownClass()
            raise RuntimeError("Preview server did not start")

        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        if cls.browser:
            cls.browser.close()
        if cls.playwright:
            cls.playwright.stop()
        if cls.server:
            cls.server.terminate()
            cls.server.wait(timeout=10)

    def new_page(self):
        context = self.browser.new_context()
        page = context.new_page()
        page.goto(BASE_URL)
        return context, page

    def test_default_timer_and_first_onboarding(self):
        context, page = self.new_page()
        try:
            guide = page.locator(".driver-popover")
            expect(guide.get_by_text("说词儿啊！", exact=True)).to_be_visible()
            expect(guide.get_by_text("帮主播盯住说话节奏")).to_be_visible()
            guide.get_by_role("button", name="Close", exact=True).click()
            timer = page.locator('[data-guide="timer"]')
            expect(timer).to_have_text("8")

            page.clock.install()
            page.reload()
            expect(timer).to_be_visible()
            page.clock.run_for(1000)
            expect(guide).to_be_hidden()
        finally:
            context.close()

    def test_system_dialog_has_install_and_help(self):
        context, page = self.new_page()
        try:
            page.get_by_role("button", name="系统").click()
            dialog = page.get_by_role("dialog", name="系统")
            expect(dialog.get_by_role("heading", name="系统")).to_be_visible()
            install = dialog.get_by_role("button", name="添加到主屏幕")
            expect(install).to_be_visible()
            expect(install).to_contain_text("桌面快捷方式权限")
            expect(dialog.get_by_role("button", name="引导 / 帮助 重新查看 YakYak 的使用方式")).to_be_visible()
        finally:
            context.close()

    def test_escape_closes_only_the_active_dialog_and_restores_focus(self):
        context, page = self.new_page()
        try:
            page.get_by_role("button", name="Close", exact=True).click()
            trigger = page.get_by_role("button", name="系统", exact=True)
            trigger.focus()
            trigger.press("Enter")
            settings = page.get_by_role("dialog", name="系统")
            expect(settings.get_by_role("button", name="关闭", exact=True)).to_be_focused()
            restore = settings.get_by_role("button", name="恢复默认", exact=False)
            restore.focus()
            restore.press("Enter")
            confirm = page.get_by_role("dialog", name="恢复默认")
            expect(confirm.get_by_role("button", name="关闭", exact=True)).to_be_focused()
            page.keyboard.press("Escape")
            expect(confirm).to_be_hidden()
            expect(restore).to_be_focused()
            page.keyboard.press("Escape")
            expect(settings).to_be_hidden()
            expect(trigger).to_be_focused()
        finally:
            context.close()

    def test_data_dialog_has_import_and_export(self):
        context, page = self.new_page()
        try:
            page.get_by_role("button", name="导入导出数据").click()
            self.assertTrue(page.get_by_role("heading", name="词库数据").is_visible())
            self.assertTrue(page.get_by_role("button", name="导入词库 选择 YakYak 导出的 JSON 文件").is_visible())
            self.assertTrue(page.get_by_role("button", name="导出词库 下载当前流程词和万能句").is_visible())
        finally:
            context.close()

    def test_editor_tour_remains_interactive_in_modal(self):
        context, page = self.new_page()
        try:
            page.get_by_role("button", name="Close", exact=True).click()
            page.get_by_role("button", name="编辑词库", exact=True).click()
            guide = page.locator(".driver-popover")
            expect(guide.get_by_text("两类词库", exact=True)).to_be_visible()
            guide.get_by_role("button", name="下一步", exact=True).click(timeout=3000)
            expect(guide.get_by_text("快速新增", exact=True)).to_be_visible()
            page.wait_for_timeout(1000)
            expect(guide.get_by_text("快速新增", exact=True)).to_be_visible()
            guide.get_by_role("button", name="下一步", exact=True).click()
            expect(guide.get_by_text("整理顺序", exact=True)).to_be_visible()
            guide.get_by_role("button", name="知道了", exact=True).click()
            expect(guide).to_be_hidden()
            expect(page.get_by_role("dialog")).to_be_visible()
            page.keyboard.press("Escape")
            expect(page.get_by_role("dialog")).to_be_hidden()
        finally:
            context.close()

    def test_startup_tour_leaves_an_early_editor_open(self):
        context = self.browser.new_context()
        page = context.new_page()
        try:
            epoch = datetime(2026, 1, 1, tzinfo=timezone.utc)
            page.clock.install(time=epoch)
            page.clock.pause_at(epoch + timedelta(seconds=1))
            page.goto(BASE_URL)
            editor = page.get_by_role("button", name="编辑词库", exact=True)
            editor.focus()
            editor.press("Enter")
            page.clock.run_for(240)
            dialog = page.get_by_role("dialog", name="编辑词库", exact=True)
            guide = dialog.locator(".driver-popover")
            expect(guide.get_by_text("两类词库", exact=True)).to_be_visible()
            page.clock.run_for(1500)
            expect(dialog).to_be_visible()
            expect(guide.get_by_text("两类词库", exact=True)).to_be_visible()
        finally:
            context.close()


if __name__ == "__main__":
    unittest.main()
