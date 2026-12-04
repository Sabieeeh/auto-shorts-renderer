import contextlib
import io
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

from news_capture import (
    _article_matches_keyword,
    _extract_article_url,
    _extract_keyword,
    _fetch_feed,
    _fetch_search_page,
    _is_indonesian_article,
    _is_indonesian_news_host,
    _is_article_url,
    _entry_is_recent,
    _published_date_is_recent,
    _prioritize_entries,
    _query_variants,
    _slug_keyword,
    capture_news_screenshots,
    is_news_disabled,
)


class NewsCaptureTests(unittest.TestCase):
    def test_extracts_hook_and_removes_markup_and_punctuation(self):
        keyword = _extract_keyword(
            "Judul awal\n[HOOK: [BOLD]Gempa[/BOLD] besar di Jakarta!]"
        )

        self.assertEqual(keyword, "Gempa besar Jakarta")

    def test_uses_first_nonempty_line_when_hook_is_absent(self):
        self.assertEqual(
            _extract_keyword("\n[SCENE] Banjir di Bandung — update terbaru"),
            "Banjir Bandung",
        )

    def test_news_tag_has_priority_over_hook(self):
        self.assertEqual(
            _extract_keyword("[HOOK: Banjir Jakarta]\n[NEWS: Bank Indonesia suku bunga]"),
            "Bank Indonesia suku bunga",
        )

    def test_query_variants_make_two_word_fallback(self):
        self.assertEqual(
            _query_variants("[HOOK: Harga beras naik tajam di Jakarta?"),
            ["Harga beras naik", "Harga beras"],
        )

    def test_query_filters_channel_and_irrelevant_context(self):
        self.assertEqual(
            _extract_keyword("[HOOK: Baduy dan kondisi ekonomi nasional terkini?]"),
            "kondisi ekonomi nasional",
        )

    def test_query_drops_headline_fillers_and_currency_noise(self):
        self.assertEqual(
            _extract_keyword("[HOOK: DOLAR SEMPAT RP 16.000, WARGA HEBOH]"),
            "DOLAR 16.000",
        )

    def test_query_preserves_important_formatted_and_plain_numbers(self):
        self.assertEqual(
            _extract_keyword("[HOOK: Harga dolar mencapai 18.800 rupiah hari ini]"),
            "Harga dolar 18.800",
        )
        self.assertEqual(
            _extract_keyword("[HOOK: Kurs dolar tembus 18800 rupiah]"),
            "Kurs dolar 18800",
        )

    def test_news_opt_out_tags(self):
        self.assertTrue(is_news_disabled("[NEWS: off]"))
        self.assertTrue(is_news_disabled("[NO_NEWS]"))
        self.assertFalse(is_news_disabled("[NEWS: kurs dolar]"))

    def test_extracts_original_url_from_bing_click_redirect(self):
        self.assertEqual(
            _extract_article_url(
                "https://www.bing.com/news/apiclick.aspx?url="
                "https%3A%2F%2Fwww.antaranews.com%2Fberita%2F123"
            ),
            "https://www.antaranews.com/berita/123",
        )

    def test_slug_is_lowercase_and_underscore_separated(self):
        self.assertEqual(_slug_keyword("Gempa Besar di Jakarta!"), "gempa_besar_di_jakarta")

    def test_prioritizes_credible_domains_without_matching_substrings(self):
        foreign = {
            "link": "https://sozcu.com.tr/article",
            "source": {"title": "Sozcu", "href": "https://sozcu.com.tr"},
        }
        source_mismatch = {
            "link": "https://kompas.com/article",
            "source": {"title": "Example", "href": "https://msn.com"},
        }
        indonesian = {
            "link": "https://www.kompas.com/article",
            "source": {"title": "Kompas", "href": "https://www.kompas.com"},
        }

        self.assertEqual(
            _prioritize_entries([foreign, source_mismatch, indonesian]),
            [indonesian],
        )
        self.assertFalse(_is_indonesian_news_host("msn.com"))
        self.assertTrue(_is_indonesian_news_host("subdomain.kontan.co.id"))
        self.assertTrue(_is_indonesian_news_host("portal.example.id"))
        self.assertTrue(_is_indonesian_article(indonesian))
        self.assertFalse(_is_indonesian_article(source_mismatch))

    def test_rejects_non_article_archive_and_search_paths(self):
        for path in (
            "/tag/dolar",
            "/tags/dolar",
            "/indeks/ekonomi",
            "/index/ekonomi",
            "/topik/dolar",
            "/topic/dolar",
            "/category/ekonomi",
            "/search?q=dolar",
            "/video/dolar",
        ):
            with self.subTest(path=path):
                self.assertFalse(_is_article_url(f"https://kompas.com{path}"))
        self.assertTrue(_is_article_url("https://kompas.com/ekonomi/123-dolar"))

    def test_rejects_rss_entries_older_than_seven_days(self):
        now = datetime(2026, 12, 4, 12, tzinfo=timezone.utc)
        recent = {
            "published_parsed": (now - timedelta(days=6)).timetuple(),
        }
        old_published_but_recent_updated = {
            "published_parsed": (now - timedelta(days=9)).timetuple(),
            "updated_parsed": (now - timedelta(days=1)).timetuple(),
        }
        old_updated = {
            "updated_parsed": (now - timedelta(days=8)).timetuple(),
        }

        self.assertTrue(_entry_is_recent(recent, now))
        self.assertFalse(_entry_is_recent(old_published_but_recent_updated, now))
        self.assertFalse(_entry_is_recent(old_updated, now))

    def test_rejects_old_article_page_published_dates(self):
        now = datetime(2026, 12, 4, 12, tzinfo=timezone.utc)
        self.assertTrue(
            _published_date_is_recent(
                (now - timedelta(days=6)).isoformat(),
                now,
            )
        )
        self.assertFalse(
            _published_date_is_recent(
                (now - timedelta(days=8)).isoformat(),
                now,
            )
        )
        self.assertTrue(_published_date_is_recent("", now))

    def test_feed_fetch_logs_http_status_and_content_size(self):
        requests_module = ModuleType("requests")
        request_calls = []

        def fake_get(url, **kwargs):
            request_calls.append((url, kwargs))
            return SimpleNamespace(
                status_code=200,
                content=b"<rss>feed</rss>",
                text="<rss>feed</rss>",
                url=url,
                raise_for_status=lambda: None,
            )

        requests_module.get = fake_get
        feedparser_module = ModuleType("feedparser")
        feedparser_module.parse = lambda content: SimpleNamespace(
            bozo=False, entries=[{"title": content}]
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
        self.assertEqual(request_calls[0][1]["timeout"], 10)
        self.assertEqual(
            request_calls[0][1]["headers"]["User-Agent"],
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36",
        )

    def test_direct_portal_search_extracts_matching_article_link(self):
        requests_module = ModuleType("requests")
        requests_module.get = lambda *_args, **_kwargs: SimpleNamespace(
            status_code=200,
            content=b"html page",
            text=(
                '<a href="/berita/123/gempa-jakarta">Gempa besar di Jakarta</a>'
                '<a href="/search?q=gempa">Gempa search page</a>'
            ),
            url="https://www.antaranews.com/search?q=gempa",
            raise_for_status=lambda: None,
        )
        output = io.StringIO()
        with (
            patch.dict(sys.modules, {"requests": requests_module}),
            contextlib.redirect_stdout(output),
        ):
            articles = _fetch_search_page(
                "https://www.antaranews.com/search?q=gempa",
                "Gempa Jakarta",
                "Antara",
            )

        self.assertEqual(articles, [{
            "title": "Gempa besar di Jakarta",
            "link": "https://www.antaranews.com/berita/123/gempa-jakarta",
        }])

    def test_direct_search_filters_archive_links(self):
        requests_module = ModuleType("requests")
        requests_module.get = lambda *_args, **_kwargs: SimpleNamespace(
            status_code=200,
            content=b"html page",
            text=(
                '<a href="/tag/dolar">Dolar Indonesia</a>'
                '<a href="/berita/123/dolar">Dolar Indonesia</a>'
            ),
            url="https://www.antaranews.com/search?q=dolar",
            raise_for_status=lambda: None,
        )
        with patch.dict(sys.modules, {"requests": requests_module}):
            articles = _fetch_search_page(
                "https://www.antaranews.com/search?q=dolar",
                "dolar",
                "Antara",
            )

        self.assertEqual(
            articles,
            [{
                "title": "Dolar Indonesia",
                "link": "https://www.antaranews.com/berita/123/dolar",
            }],
        )

    def test_article_matches_on_one_core_keyword_with_at_least_four_letters(self):
        self.assertTrue(
            _article_matches_keyword(
                {"title": "Kurs dolar menguat", "summary": ""},
                "kurs dolar",
            )
        )
        self.assertFalse(
            _article_matches_keyword({"title": "Rupiah melemah", "summary": ""}, "rp")
        )

    def test_shorter_query_is_tried_before_reporting_failure(self):
        attempted_urls = []
        failures = []

        def empty_feed(url, _label):
            attempted_urls.append(url)
            return []

        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8") as transcript:
            transcript.write("[HOOK: Harga beras naik tajam]")
            transcript.flush()
            with (
                patch("news_capture._fetch_feed", side_effect=empty_feed),
                patch("news_capture._search_direct_portals", return_value=[]),
            ):
                result = capture_news_screenshots(
                    transcript.name,
                    tempfile.gettempdir(),
                    on_failure=lambda query, reason: failures.append((query, reason)),
                )

        self.assertEqual(result, [])
        self.assertTrue(any("q=Harga%20beras%20naik" in url for url in attempted_urls))
        self.assertTrue(any(
            "q=Harga%20beras&mkt=id-ID&cc=ID&setlang=id&format=rss" in url
            for url in attempted_urls
        ))
        self.assertEqual(len(failures), 1)
        self.assertEqual(failures[0][0], "Harga beras")
        self.assertIn("tidak menemukan artikel", failures[0][1])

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
        self.assertIn("[news] Gagal mencari berita", output.getvalue())

    def test_opt_out_returns_empty_without_search_or_failure_callback(self):
        failures = []
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8") as transcript:
            transcript.write("[NEWS: off]\n[HOOK: Dolar sempat naik]")
            transcript.flush()
            with patch("news_capture._fetch_feed") as fetch_feed:
                result = capture_news_screenshots(
                    transcript.name,
                    tempfile.gettempdir(),
                    on_failure=lambda query, reason: failures.append((query, reason)),
                )

        self.assertEqual(result, [])
        fetch_feed.assert_not_called()
        self.assertEqual(failures, [])

    def test_direct_media_fallback_matches_query_and_returns_article_details(self):
        class FakePage:
            url = "https://www.cnnindonesia.com/nasional/berita"
            language = "id-ID"

            def goto(self, url, **kwargs):
                self.url = url
                return SimpleNamespace(status=200)

            def locator(self, _selector):
                return SimpleNamespace(
                    first=SimpleNamespace(wait_for=lambda **_kwargs: None)
                )

            def evaluate(self, script):
                if "document.documentElement.lang" in script:
                    return {"lang": self.language, "text": "Berita terbaru Indonesia"}

            def screenshot(self, path, **_kwargs):
                with open(path, "wb") as screenshot_file:
                    screenshot_file.write(b"x" * 25000)

        fake_page = FakePage()

        class FakeBrowser:
            version = "131.0.0.0"

            def new_context(self, **_kwargs):
                return SimpleNamespace(new_page=lambda: fake_page)

            def close(self):
                pass

        fake_browser = FakeBrowser()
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
                    "source": {
                        "href": "https://www.cnnindonesia.com",
                    },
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

    def test_skips_article_with_non_indonesian_document_language(self):
        class FakePage:
            url = "https://www.kompas.com/article"

            def goto(self, url, **_kwargs):
                self.url = url
                return SimpleNamespace(status=200)

            def locator(self, _selector):
                return SimpleNamespace(
                    first=SimpleNamespace(wait_for=lambda **_kwargs: None)
                )

            def evaluate(self, script):
                if "document.documentElement.lang" in script:
                    return {"lang": "tr-TR", "text": "Dolar haberi Türkiye"}

            def screenshot(self, *_args, **_kwargs):
                raise AssertionError("Non-Indonesian page must not be screenshotted")

        fake_page = FakePage()
        fake_browser = SimpleNamespace(
            version="131.0.0.0",
            new_context=lambda **_kwargs: SimpleNamespace(new_page=lambda: fake_page),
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
        entries = [{
            "title": "Dolar article",
            "link": "https://www.kompas.com/article",
            "source": {"href": "https://www.kompas.com"},
        }]

        with tempfile.TemporaryDirectory() as output_dir:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8") as transcript:
                transcript.write("[HOOK: Dolar]")
                transcript.flush()
                with (
                    patch("news_capture._fetch_feed", return_value=entries),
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
        self.assertIn("lang='tr-tr'", output.getvalue())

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
                if "document.documentElement.lang" in script:
                    return {"lang": "id-ID", "text": "Berita terbaru Indonesia"}

            def screenshot(self, path, **_kwargs):
                self.screenshot_count += 1
                with open(path, "wb") as screenshot_file:
                    size = 14999 if self.screenshot_count == 1 else 15000
                    screenshot_file.write(b"x" * size)

        class FakeContext:
            def __init__(self, browser):
                self.browser = browser

            def new_page(self):
                return self.browser.page

        class FakeBrowser:
            def __init__(self):
                self.page = FakePage()
                self.version = "131.0.0.0"
                self.context_options = {}
                self.launch_options = {}

            def new_context(self, **kwargs):
                self.context_options = kwargs
                return FakeContext(self)

            def launch(self, **kwargs):
                self.launch_options = kwargs
                return self

            def close(self):
                pass

        class FakePlaywrightContext:
            def __init__(self, browser):
                self.chromium = SimpleNamespace(launch=browser.launch)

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
            {
                "title": "Antara report",
                "link": "https://www.antaranews.com/report",
                "source": {
                    "title": "Antara",
                    "href": "https://www.antaranews.com",
                },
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
            self.assertEqual(fake_browser.context_options["viewport"], {"width": 430, "height": 760})
            self.assertEqual(fake_browser.context_options["device_scale_factor"], 2.5)
            self.assertEqual(fake_browser.context_options["locale"], "id-ID")
            self.assertEqual(fake_browser.context_options["timezone_id"], "Asia/Jakarta")
            self.assertEqual(
                fake_browser.context_options["extra_http_headers"],
                {"Accept-Language": "id-ID,id;q=0.9"},
            )
            self.assertIn("Chrome/131.0.0.0", fake_browser.context_options["user_agent"])
            self.assertEqual(
                fake_browser.launch_options["args"],
                ["--disable-blink-features=AutomationControlled"],
            )
            self.assertEqual(
                [call[0] for call in fake_browser.page.goto_calls],
                [
                    "https://tempo.co/report",
                    "https://kompas.com/report",
                    "https://www.antaranews.com/report",
                ],
            )
            self.assertTrue(all(call[1]["timeout"] == 15000 for call in fake_browser.page.goto_calls))
            self.assertTrue(all(call[1]["wait_until"] == "networkidle" for call in fake_browser.page.goto_calls))
            self.assertEqual(rss_urls, [
                "https://www.bing.com/news/search?q=Gempa%20Besar%20Jakarta"
                "&mkt=id-ID&cc=ID&setlang=id&format=rss"
            ])
            self.assertEqual(fake_browser.page.locator_selector, "h1")
            self.assertEqual(len(fake_browser.page.h1_waits), 3)
            css_evaluations = [
                script for script in fake_browser.page.evaluations
                if "zIndex > 999" in script
            ]
            self.assertEqual(len(css_evaluations), 3)
            self.assertIn("window.innerHeight * 0.35", css_evaluations[0])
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
            version="131.0.0.0",
            new_context=lambda **_kwargs: SimpleNamespace(
                new_page=lambda: fake_page
            ),
            close=lambda: None,
        )
        fake_playwright = SimpleNamespace(
            chromium=SimpleNamespace(launch=lambda **_kwargs: fake_browser)
        )

        fake_entries = [
                {
                    "title": "Article",
                    "link": "https://www.kompas.com/article",
                    "source": {"href": "https://www.kompas.com"},
                }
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
