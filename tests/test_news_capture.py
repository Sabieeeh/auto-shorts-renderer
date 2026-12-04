import contextlib
import io
import sys
import tempfile
import unittest
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

from news_capture import (
    _extract_keyword,
    _fetch_feed,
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

    def test_feed_fetch_logs_http_status_and_content_size(self):
        requests_module = ModuleType("requests")
        requests_module.get = lambda *_args, **_kwargs: SimpleNamespace(
            status_code=200,
            content=b"<rss>feed</rss>",
            raise_for_status=lambda: None,
        )
        feedparser_module = ModuleType("feedparser")
        feedparser_module.parse = lambda content: SimpleNamespace(
            bozo=False, entries=[{"title": content.decode()}]
        )
        output = io.StringIO()
        with (
            patch.dict(
                sys.modules,
                {"requests": requests_module, "feedparser": feedparser_module},
            ),
            contextlib.redirect_stdout(output),
        ):
            result = _fetch_feed("https://example.org/rss", "test feed")

        self.assertEqual(result, [{"title": "<rss>feed</rss>"}])
        self.assertIn("URL yang dicoba (test feed): https://example.org/rss", output.getvalue())
        self.assertIn("status HTTP 200, ukuran 15 bytes", output.getvalue())

    def test_rss_failure_returns_empty_list_and_warning(self):
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8") as transcript:
            transcript.write("[HOOK: Gempa di Jakarta]")
            transcript.flush()

            def fail_rss(_url, _label):
                raise RuntimeError("RSS unavailable")

            output = io.StringIO()
            with (
                patch("news_capture._fetch_feed", side_effect=fail_rss),
                contextlib.redirect_stdout(output),
            ):
                result = capture_news_screenshots(transcript.name, tempfile.gettempdir())

        self.assertEqual(result, [])
        self.assertIn("[news] Peringatan:", output.getvalue())

    def test_direct_media_fallback_matches_query_and_returns_article_details(self):
        class FakePage:
            url = "https://www.cnnindonesia.com/nasional/berita"

            def goto(self, url, **kwargs):
                self.url = url
                return SimpleNamespace(status=200)

            def locator(self, _selector):
                return SimpleNamespace(
                    first=SimpleNamespace(wait_for=lambda **_kwargs: None)
                )

            def evaluate(self, _script):
                pass

            def screenshot(self, path, **_kwargs):
                with open(path, "wb") as screenshot_file:
                    screenshot_file.write(b"x" * 25000)

        fake_page = FakePage()
        fake_browser = SimpleNamespace(
            new_page=lambda **_kwargs: fake_page,
            close=lambda: None,
        )
        fake_playwright = SimpleNamespace(
            chromium=SimpleNamespace(launch=lambda **_kwargs: fake_browser)
        )

        class FakePlaywrightManager:
            def __enter__(self):
                return fake_playwright

            def __exit__(self, *_args):
                pass

        playwright_module = ModuleType("playwright")
        playwright_module.__path__ = []
        sync_api_module = ModuleType("playwright.sync_api")
        sync_api_module.sync_playwright = FakePlaywrightManager
        sync_api_module.TimeoutError = TimeoutError
        feed_results = {
            "https://www.bing.com/news/search": [],
            "https://news.google.com/rss/search": [],
            "https://www.cnbcindonesia.com/rss": [
                {
                    "title": "Berita tidak relevan",
                    "link": "https://cnbcindonesia.com/berita-lain",
                    "summary": "Topik lain",
                },
                {
                    "title": "Gempa besar mengguncang Jakarta",
                    "link": "https://www.cnnindonesia.com/nasional/berita",
                    "summary": "Informasi gempa terkini",
                },
            ],
        }

        def fake_fetch(url, _label):
            for prefix, result in feed_results.items():
                if url.startswith(prefix):
                    return result
            return []

        with tempfile.TemporaryDirectory() as output_dir:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8") as transcript:
                transcript.write("[HOOK: Gempa Jakarta]")
                transcript.flush()
                callback_calls = []
                with (
                    patch("news_capture._fetch_feed", side_effect=fake_fetch),
                    patch.dict(
                        sys.modules,
                        {
                            "playwright": playwright_module,
                            "playwright.sync_api": sync_api_module,
                        },
                    ),
                ):
                    result = capture_news_screenshots(
                        transcript.name,
                        output_dir,
                        on_capture=lambda *args: callback_calls.append(args),
                    )

        self.assertEqual(len(result), 1)
        self.assertEqual(
            callback_calls,
            [(
                result[0],
                "Gempa besar mengguncang Jakarta",
                "https://www.cnnindonesia.com/nasional/berita",
            )],
        )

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
                self.url = url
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

        def parse_rss(url, _label):
            rss_urls.append(url)
            return entries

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
                with (
                    patch("news_capture._fetch_feed", side_effect=parse_rss),
                    patch.dict(
                        sys.modules,
                        {
                            "playwright": playwright_module,
                            "playwright.sync_api": sync_api_module,
                        },
                    ),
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

        fake_entries = [
                {"title": "Article", "link": "https://example.org/article"}
        ]
        playwright_module = ModuleType("playwright")
        playwright_module.__path__ = []
        sync_api_module = ModuleType("playwright.sync_api")
        sync_api_module.sync_playwright = FakePlaywrightManager
        sync_api_module.TimeoutError = TimeoutError

        with tempfile.TemporaryDirectory() as output_dir:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8") as transcript:
                transcript.write("[HOOK: Gempa Jakarta]")
                transcript.flush()
                with (
                    patch("news_capture._fetch_feed", return_value=fake_entries),
                    patch.dict(
                        sys.modules,
                        {
                            "playwright": playwright_module,
                            "playwright.sync_api": sync_api_module,
                        },
                    ),
                ):
                    output = io.StringIO()
                    with contextlib.redirect_stdout(output):
                        result = capture_news_screenshots(transcript.name, output_dir)

            self.assertEqual(result, [])
            self.assertIn("document load timed out", output.getvalue())


if __name__ == "__main__":
    unittest.main()
