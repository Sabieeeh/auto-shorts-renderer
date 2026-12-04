import contextlib
import io
import sys
import tempfile
import unittest
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

from news_capture import (
    _extract_keyword,
    _prioritize_entries,
    _slug_keyword,
    capture_news_screenshots,
)


class NewsCaptureTests(unittest.TestCase):
    def test_extracts_hook_and_removes_markup_and_punctuation(self):
        keyword = _extract_keyword(
            "Judul awal\n[HOOK: [BOLD]Gempa[/BOLD] besar di Jakarta!]"
        )

        self.assertEqual(keyword, "Gempa besar di Jakarta")

    def test_uses_first_nonempty_line_when_hook_is_absent(self):
        self.assertEqual(
            _extract_keyword("\n[SCENE] Banjir di Bandung — update terbaru"),
            "Banjir di Bandung update terbaru",
        )

    def test_slug_is_lowercase_and_underscore_separated(self):
        self.assertEqual(_slug_keyword("Gempa Besar di Jakarta!"), "gempa_besar_di_jakarta")

    def test_prioritizes_credible_domains_without_matching_substrings(self):
        unrelated = {
            "link": "https://news.google.com/rss/articles/1",
            "source": {"title": "Example", "href": "https://kompas.com.example.org"},
        }
        credible = {
            "link": "https://news.google.com/rss/articles/2",
            "source": {"title": "Kompas.com", "href": "https://www.kompas.com"},
        }

        self.assertEqual(_prioritize_entries([unrelated, credible]), [credible, unrelated])

    def test_rss_failure_returns_empty_list_and_warning(self):
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8") as transcript:
            transcript.write("[HOOK: Gempa di Jakarta]")
            transcript.flush()

            def fail_rss(_url):
                raise RuntimeError("RSS unavailable")

            fake_feedparser = SimpleNamespace(
                parse=fail_rss
            )
            output = io.StringIO()
            with patch.dict(sys.modules, {"feedparser": fake_feedparser}), contextlib.redirect_stdout(output):
                result = capture_news_screenshots(transcript.name, tempfile.gettempdir())

        self.assertEqual(result, [])
        self.assertIn("[news] Peringatan:", output.getvalue())

    def test_captures_prioritized_articles_with_mobile_viewport(self):
        class FakePage:
            def __init__(self):
                self.goto_calls = []
                self.evaluations = []
                self.h1_waits = []
                self.screenshot_count = 0
                self.load_state_waits = []
                self.timeouts = []

            def goto(self, url, **kwargs):
                self.goto_calls.append((url, kwargs))
                if url == "https://tempo.co/report":
                    raise TimeoutError("network idle timed out")

            def wait_for_load_state(self, state, **kwargs):
                self.load_state_waits.append((state, kwargs))

            def wait_for_timeout(self, timeout):
                self.timeouts.append(timeout)

            def locator(self, selector):
                self.locator_selector = selector
                return SimpleNamespace(
                    first=SimpleNamespace(
                        wait_for=lambda **kwargs: self.h1_waits.append(kwargs)
                    )
                )

            def evaluate(self, script):
                self.evaluations.append(script)

            def screenshot(self, path, **_kwargs):
                self.screenshot_count += 1
                with open(path, "wb") as screenshot_file:
                    size = 24999 if self.screenshot_count == 1 else 25000
                    screenshot_file.write(b"x" * size)

        class FakeBrowser:
            def __init__(self):
                self.page = FakePage()
                self.viewport = None

            def new_page(self, **kwargs):
                self.viewport = kwargs["viewport"]
                return self.page

            def close(self):
                pass

        class FakePlaywrightContext:
            def __init__(self, browser):
                self.chromium = SimpleNamespace(
                    launch=lambda **_kwargs: browser
                )

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                pass

        entries = [
            {
                "title": "General news",
                "link": "https://example.org/article",
                "source": {"title": "Example", "href": "https://example.org"},
            },
            {
                "title": "Tempo report",
                "link": "https://tempo.co/report",
                "source": {"title": "Tempo.co", "href": "https://tempo.co"},
            },
            {
                "title": "Kompas report",
                "link": "https://kompas.com/report",
                "source": {"title": "Kompas.com", "href": "https://kompas.com"},
            },
        ]
        rss_urls = []

        def parse_rss(url):
            rss_urls.append(url)
            return SimpleNamespace(entries=entries)

        fake_feedparser = SimpleNamespace(
            parse=parse_rss
        )
        fake_browser = FakeBrowser()
        playwright_module = ModuleType("playwright")
        playwright_module.__path__ = []
        sync_api_module = ModuleType("playwright.sync_api")
        sync_api_module.sync_playwright = lambda: FakePlaywrightContext(fake_browser)
        sync_api_module.TimeoutError = TimeoutError

        with tempfile.TemporaryDirectory() as output_dir:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8") as transcript:
                transcript.write("[HOOK: Gempa Besar Jakarta]")
                transcript.flush()
                with patch.dict(
                    sys.modules,
                    {
                        "feedparser": fake_feedparser,
                        "playwright": playwright_module,
                        "playwright.sync_api": sync_api_module,
                    },
                ):
                    result = capture_news_screenshots(transcript.name, output_dir)

            self.assertEqual(
                [path.rsplit("/", 1)[-1] for path in result],
                [
                    "01_berita_gempa_besar_jakarta.png",
                    "02_berita_gempa_besar_jakarta.png",
                ],
            )
            self.assertEqual(fake_browser.viewport, {"width": 1080, "height": 1350})
            self.assertEqual(
                [call[0] for call in fake_browser.page.goto_calls],
                [
                    "https://tempo.co/report",
                    "https://kompas.com/report",
                    "https://example.org/article",
                ],
            )
            self.assertTrue(all(call[1]["timeout"] == 15000 for call in fake_browser.page.goto_calls))
            self.assertTrue(all(call[1]["wait_until"] == "networkidle" for call in fake_browser.page.goto_calls))
            self.assertEqual(rss_urls, [
                "https://www.bing.com/news/search?q=Gempa%20Besar%20Jakarta&format=rss"
            ])
            self.assertEqual(fake_browser.page.locator_selector, "h1")
            self.assertEqual(len(fake_browser.page.h1_waits), 3)
            self.assertEqual(len(fake_browser.page.evaluations), 3)
            self.assertIn("zIndex > 999", fake_browser.page.evaluations[0])
            self.assertIn("window.innerHeight * 0.35", fake_browser.page.evaluations[0])
            self.assertEqual(
                fake_browser.page.load_state_waits,
                [("domcontentloaded", {"timeout": 15000})],
            )
            self.assertEqual(fake_browser.page.timeouts, [3000])

    def test_navigation_failure_returns_empty_list(self):
        class FakePage:
            def goto(self, *_args, **_kwargs):
                raise TimeoutError("page navigation timed out")

            def wait_for_load_state(self, *_args, **_kwargs):
                raise TimeoutError("document load timed out")

            def wait_for_timeout(self, _timeout):
                pass

        class FakePlaywrightManager:
            def __enter__(self):
                return fake_playwright

            def __exit__(self, *_args):
                pass

        fake_page = FakePage()
        fake_browser = SimpleNamespace(
            new_page=lambda **_kwargs: fake_page,
            close=lambda: None,
        )
        fake_playwright = SimpleNamespace(
            chromium=SimpleNamespace(launch=lambda **_kwargs: fake_browser)
        )

        fake_feedparser = SimpleNamespace(
            parse=lambda _url: SimpleNamespace(entries=[
                {"title": "Article", "link": "https://example.org/article"}
            ])
        )
        playwright_module = ModuleType("playwright")
        playwright_module.__path__ = []
        sync_api_module = ModuleType("playwright.sync_api")
        sync_api_module.sync_playwright = FakePlaywrightManager
        sync_api_module.TimeoutError = TimeoutError

        with tempfile.TemporaryDirectory() as output_dir:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8") as transcript:
                transcript.write("[HOOK: Gempa Jakarta]")
                transcript.flush()
                with patch.dict(
                    sys.modules,
                    {
                        "feedparser": fake_feedparser,
                        "playwright": playwright_module,
                        "playwright.sync_api": sync_api_module,
                    },
                ):
                    output = io.StringIO()
                    with contextlib.redirect_stdout(output):
                        result = capture_news_screenshots(transcript.name, output_dir)

            self.assertEqual(result, [])
            self.assertIn("document load timed out", output.getvalue())


if __name__ == "__main__":
    unittest.main()
