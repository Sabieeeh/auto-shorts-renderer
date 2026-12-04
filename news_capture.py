"""Capture current-news article pages as still B-roll images."""

import os
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from typing import Any, Callable, Optional
from urllib.parse import parse_qs, quote, unquote, urljoin, urlparse

_DIRECT_FEEDS = (
    "https://www.cnbcindonesia.com/rss",
    "https://www.cnbcindonesia.com/market/rss",
    "https://www.cnbcindonesia.com/news/rss",
    "https://www.antaranews.com/rss/ekonomi.xml",
    "https://www.antaranews.com/rss/terkini.xml",
    "https://www.republika.co.id/rss",
)
_QUERY_STOPWORDS = {
    "ada", "akan", "atau", "bahwa", "dan", "dari", "di", "dengan", "ini",
    "itu", "ke", "karena", "para", "pada", "saat", "sebagai", "yang",
    "apa", "apakah", "bagaimana", "mengapa", "kenapa", "terbaru", "hari",
    "ini", "video", "channel", "kanal", "resmi", "update", "berita",
    "youtube", "tiktok", "shorts", "short", "auto", "renderer", "baduy",
    "sempat", "rp", "rupiah", "geger", "viral", "heboh", "ternyata",
    "langsung", "tetap", "tenang", "jagat", "maya", "warga",
    "masyarakat", "kota", "indonesia",
    "mencapai",
}

_TRUSTED_DOMAINS = (
    "kompas.com",
    "tempo.co",
    "detik.com",
    "cnnindonesia.com",
    "cnbcindonesia.com",
    "antaranews.com",
    "antara.com",
    "bisnis.com",
    "kontan.co.id",
    "katadata.co.id",
    "republika.co.id",
    "liputan6.com",
    "kumparan.com",
    "tribunnews.com",
    "okezone.com",
    "sindonews.com",
    "suara.com",
    "mediaindonesia.com",
    "jawapos.com",
    "merdeka.com",
    "viva.co.id",
    "idntimes.com",
)
_TRUSTED_SOURCE_NAMES = (
    "kompas",
    "tempo",
    "detik",
    "cnn indonesia",
    "cnbc indonesia",
    "antara",
)


def _extract_tag(transcript: str, tag_name: str) -> Optional[str]:
    match = re.search(rf"\[{re.escape(tag_name)}\s*:\s*", transcript, re.IGNORECASE)
    if not match:
        return None

    start = match.end()
    depth = 0
    end = start
    while end < len(transcript):
        if transcript[end] == "[":
            depth += 1
        elif transcript[end] == "]":
            if depth == 0:
                break
            depth -= 1
        end += 1
    return transcript[start:end]


def _clean_query_text(text: str) -> str:
    text = re.sub(r"<[^>]*>|\[[^\]]*\]", " ", text)
    text = text.replace("_", " ")
    return " ".join(re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE).split())


def _extract_keyword(transcript: str) -> str:
    news_tag = _extract_tag(transcript, "NEWS")
    if news_tag is not None:
        return _clean_query_text(news_tag)[:160].strip()

    source = _extract_tag(transcript, "HOOK")
    if source is None:
        source = next((line for line in transcript.splitlines() if line.strip()), "")
    source = re.sub(r"<[^>]*>|\[[^\]]*\]", " ", source).replace("_", " ")
    words = re.findall(
        r"\d{1,3}(?:[.,]\d{3})+|\d+|[^\W\d_]+",
        source,
        flags=re.UNICODE,
    )
    keywords = [
        word for word in words
        if (
            (
                len(word) > 1 and any(character.isalpha() for character in word)
                or word.isdigit() or bool(re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", word))
            )
            and word.lower() not in _QUERY_STOPWORDS
        )
    ]
    selected = keywords[:3]
    important_number = next(
        (
            word for word in keywords
            if word.isdigit() or re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", word)
        ),
        None,
    )
    if important_number and important_number not in selected:
        selected = keywords[:2] + [important_number]
    return " ".join(selected)


def is_news_disabled(transcript: str) -> bool:
    news_tag = _extract_tag(transcript, "NEWS")
    return (
        (news_tag is not None and news_tag.strip().lower() == "off")
        or re.search(r"\[\s*NO_NEWS\s*\]", transcript, re.IGNORECASE) is not None
    )


def _query_variants(transcript: str) -> list[str]:
    primary = _extract_keyword(transcript)
    if not primary:
        return []
    primary_tokens = primary.split()
    fallback = " ".join(primary_tokens[:2])
    return [primary] if fallback.lower() == primary.lower() else [primary, fallback]


def _extract_article_url(url: str) -> str:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if host == "bing.com" or host.endswith(".bing.com"):
        original_url = parse_qs(parsed.query).get("url", [])
        if original_url:
            return unquote(original_url[0])
    return url


def _slug_keyword(keyword: str) -> str:
    normalized = unicodedata.normalize("NFKD", keyword).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "_", normalized.lower()).strip("_")
    return slug[:80].rstrip("_") or "berita"


def _is_article_url(url: str) -> bool:
    path = urlparse(url).path.lower()
    return not re.search(
        r"/(?:tags?|indeks|index|topik|topic|category|search|video)(?:/|$)",
        path,
    )


def _entry_is_recent(entry: Any, now: Optional[datetime] = None) -> bool:
    for field in ("published_parsed", "updated_parsed"):
        parsed_date = entry.get(field)
        if not parsed_date:
            continue
        try:
            published_at = datetime(*parsed_date[:6], tzinfo=timezone.utc)
        except (TypeError, ValueError, OverflowError):
            continue
        break
    else:
        return True
    current_time = now or datetime.now(timezone.utc)
    return current_time - published_at <= timedelta(days=7)


def _published_date_is_recent(value: Any, now: Optional[datetime] = None) -> bool:
    if not value:
        return True
    try:
        published_at = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
        if published_at.tzinfo is None:
            published_at = published_at.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return True
    current_time = now or datetime.now(timezone.utc)
    return current_time - published_at.astimezone(timezone.utc) <= timedelta(days=7)


def _is_indonesian_news_host(hostname: str) -> bool:
    host = hostname.lower().rstrip(".")
    return (
        any(host == domain or host.endswith(f".{domain}") for domain in _TRUSTED_DOMAINS)
        or host.endswith(".co.id")
        or host.endswith(".id")
    )


def _is_indonesian_article(entry: Any) -> bool:
    link = _extract_article_url(str(entry.get("link", "")))
    link_host = (urlparse(link).hostname or "").lower()
    if not _is_indonesian_news_host(link_host) or not _is_article_url(link):
        return False

    source = entry.get("source") or {}
    source_link = source.get("href", "") if hasattr(source, "get") else ""
    if source_link:
        source_host = (urlparse(str(source_link)).hostname or "").lower()
        if not _is_indonesian_news_host(source_host):
            return False
    return True


def _prioritize_entries(entries: list[Any]) -> list[Any]:
    def priority(item: tuple[int, Any]) -> tuple[int, int]:
        index, entry = item
        source = entry.get("source") or {}
        source_link = source.get("href", "") if hasattr(source, "get") else ""
        source_name = source.get("title", "") if hasattr(source, "get") else ""
        hostnames = (
            (urlparse(entry.get("link", "")).hostname or "").lower(),
            (urlparse(source_link).hostname or "").lower(),
        )
        trusted = any(
            hostname == domain or hostname.endswith(f".{domain}")
            for hostname in hostnames
            for domain in _TRUSTED_DOMAINS
        ) or any(name in str(source_name).lower() for name in _TRUSTED_SOURCE_NAMES)
        return (0 if trusted else 1, index)

    ranked = sorted(
        (
            item for item in enumerate(entries)
            if _is_indonesian_article(item[1]) and _entry_is_recent(item[1])
        ),
        key=priority,
    )
    return [entry for _, entry in ranked]


def _article_matches_keyword(entry: Any, keyword: str) -> bool:
    tokens = {
        token.lower()
        for token in re.findall(r"\w+", keyword, flags=re.UNICODE)
        if len(token) >= 4 and token.lower() not in _QUERY_STOPWORDS
    }
    if not tokens:
        return False
    source_text = " ".join(
        str(entry.get(field, ""))
        for field in ("title", "summary", "description")
    ).lower()
    article_tokens = set(re.findall(r"\w+", source_text, flags=re.UNICODE))
    return bool(tokens & article_tokens)


def _fetch_feed(url: str, label: str) -> list[Any]:
    print(f"[news] URL yang dicoba ({label}): {url}")
    try:
        import feedparser
        import requests

        response = requests.get(
            url,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/131.0.0.0 Safari/537.36"
                )
            },
            timeout=10,
        )
        content = response.content
        print(
            f"[news] RSS {label}: status HTTP {response.status_code}, "
            f"ukuran {len(content)} bytes"
        )
        response.raise_for_status()
        parsed = feedparser.parse(response.text)
        if getattr(parsed, "bozo", False):
            print(
                f"[news] Peringatan: RSS {label} gagal diparse: "
                f"{getattr(parsed, 'bozo_exception', 'kesalahan format')}"
            )
        return list(getattr(parsed, "entries", []))
    except Exception as error:
        print(f"[news] Peringatan: RSS {label} gagal: {type(error).__name__}: {error}")
        return []


class _SearchResultsParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.results: list[tuple[str, str]] = []
        self._href: Optional[str] = None
        self._text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, Optional[str]]]) -> None:
        if tag.lower() == "a":
            self._href = dict(attrs).get("href")
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "a" and self._href is not None:
            title = " ".join(" ".join(self._text).split())
            if title:
                self.results.append((self._href, title))
            self._href = None
            self._text = []


def _fetch_search_page(url: str, query: str, label: str) -> list[dict[str, str]]:
    print(f"[news] URL yang dicoba ({label}): {url}")
    try:
        import requests

        response = requests.get(
            url,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"},
            timeout=10,
        )
        print(
            f"[news] Pencarian {label}: status HTTP {response.status_code}, "
            f"ukuran {len(response.content)} bytes"
        )
        response.raise_for_status()
        parser = _SearchResultsParser()
        parser.feed(response.text)
        found: list[dict[str, str]] = []
        for href, title in parser.results:
            article_url = urljoin(response.url, href)
            host = (urlparse(article_url).hostname or "").lower()
            if not _is_indonesian_news_host(host) or not _is_article_url(article_url):
                continue
            entry = {"title": title, "link": article_url}
            if _article_matches_keyword(entry, query):
                found.append(entry)
        return found
    except Exception as error:
        print(f"[news] Peringatan: pencarian {label} gagal: {type(error).__name__}: {error}")
        return []


def _search_direct_portals(query: str) -> list[dict[str, str]]:
    encoded_query = quote(query, safe="")
    portal_searches = (
        (
            f"https://www.antaranews.com/search?q={encoded_query}",
            "Antara",
        ),
        (
            f"https://www.cnbcindonesia.com/search?query={encoded_query}",
            "CNBC Indonesia",
        ),
    )
    results: list[dict[str, str]] = []
    for url, label in portal_searches:
        results.extend(_fetch_search_page(url, query, label))
    return results


def capture_news_screenshots(
    transkrip_path: str,
    output_dir: str,
    max_images: int = 2,
    on_capture: Optional[Callable[[str, str, str], None]] = None,
    on_failure: Optional[Callable[[str, str], None]] = None,
) -> list[str]:
    created_paths: list[str] = []
    keyword = ""

    def report_failure(query: str, reason: str) -> None:
        print(f"[news] Gagal mencari berita (query: '{query}'): {reason}")
        if on_failure:
            try:
                on_failure(query, reason)
            except Exception as callback_error:
                print(
                    f"[news] Peringatan: callback kegagalan gagal: "
                    f"{type(callback_error).__name__}: {callback_error}"
                )

    try:
        with open(transkrip_path, encoding="utf-8-sig") as transcript_file:
            transcript = transcript_file.read()
        if is_news_disabled(transcript):
            print("[news] Pencarian berita dinonaktifkan oleh tag transkrip.")
            return []
        query_variants = _query_variants(transcript)
        if not query_variants:
            report_failure("", "tag [NEWS]/[HOOK] atau teks naskah tidak berisi kata kunci")
            return []

        articles: list[Any] = []
        attempted_query = query_variants[0]
        for query_index, query in enumerate(query_variants):
            attempted_query = query
            print(f"[news] Query berita {'utama' if query_index == 0 else 'cadangan'}: {query}")
            bing_url = (
                "https://www.bing.com/news/search?q="
                f"{quote(query, safe='')}&mkt=id-ID&cc=ID&setlang=id&format=rss"
            )
            google_url = (
                "https://news.google.com/rss/search?q="
                f"{quote(query, safe='')}&hl=id&gl=ID&ceid=ID:id"
            )
            entries = _fetch_feed(bing_url, "Bing News")
            articles = [
                {**entry, "link": _extract_article_url(str(entry.get("link", "")))}
                for entry in entries
                if entry.get("link") and entry.get("title")
                and _is_indonesian_article(entry)
                and _entry_is_recent(entry)
            ]
            if not articles:
                entries = _fetch_feed(google_url, "Google News")
                articles = [
                    entry for entry in entries
                    if entry.get("link") and entry.get("title")
                    and _is_indonesian_article(entry)
                    and _entry_is_recent(entry)
                ]
            if not articles:
                print("[news] RSS pencarian kosong/terblokir; mencoba RSS media Indonesia.")
                direct_entries: list[Any] = []
                for feed_url in _DIRECT_FEEDS:
                    feed_entries = _fetch_feed(feed_url, urlparse(feed_url).netloc)
                    direct_entries.extend(
                        entry for entry in feed_entries
                        if entry.get("link")
                        and entry.get("title")
                        and _is_indonesian_article(entry)
                        and _entry_is_recent(entry)
                        and _article_matches_keyword(entry, query)
                    )
                articles = direct_entries
            if not articles:
                articles = _search_direct_portals(query)
            if articles:
                break

        articles = _prioritize_entries(articles)
        if not articles:
            report_failure(
                attempted_query,
                "RSS dan pencarian portal berita tidak menemukan artikel yang cocok",
            )
            return []

        from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
        from playwright.sync_api import sync_playwright

        os.makedirs(output_dir, exist_ok=True)
        slug = _slug_keyword(query_variants[0])
        image_limit = max(0, min(max_images, 2))
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                headless=True,
                args=["--disable-blink-features=AutomationControlled"],
            )
            try:
                version = re.sub(r"[^0-9.]", "", browser.version) or "131.0.0.0"
                context = browser.new_context(
                    viewport={"width": 430, "height": 760},
                    device_scale_factor=2.5,
                    user_agent=(
                        "Mozilla/5.0 (Linux; Android 15; Pixel 9 Pro) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        f"Chrome/{version} Mobile Safari/537.36"
                    ),
                    locale="id-ID",
                    timezone_id="Asia/Jakarta",
                    extra_http_headers={"Accept-Language": "id-ID,id;q=0.9"},
                )
                page = context.new_page()
                for article in articles:
                    if len(created_paths) >= image_limit:
                        break
                    try:
                        article_url = article["link"]
                        print(f"[news] URL artikel yang dicoba: {article_url}")
                        response = None
                        try:
                            response = page.goto(
                                article_url, wait_until="networkidle", timeout=15000
                            )
                        except PlaywrightTimeoutError:
                            response = page.wait_for_load_state(
                                "domcontentloaded", timeout=15000
                            )
                            page.wait_for_timeout(3000)
                        status = getattr(response, "status", None)
                        print(
                            f"[news] Artikel status HTTP {status if status is not None else 'tidak tersedia'}; "
                            f"URL akhir: {page.url}"
                        )
                        final_host = (urlparse(page.url).hostname or "").lower()
                        if final_host == "news.google.com" or final_host.endswith(".news.google.com"):
                            print("[news] Peringatan: redirect Google News tidak mencapai artikel; dilewati.")
                            continue
                        if not _is_indonesian_news_host(final_host):
                            print(
                                f"[news] Peringatan: artikel berpindah ke domain luar Indonesia "
                                f"({final_host}); dilewati."
                            )
                            continue
                        page.locator("h1").first.wait_for(state="visible", timeout=10000)
                        page_language = page.evaluate("""() => ({
                            lang: document.documentElement.lang || "",
                            text: document.body ? document.body.innerText : "",
                            published: document.querySelector(
                                'meta[property="article:published_time"], meta[name="article:published_time"]'
                            )?.content || document.querySelector("time[datetime]")?.dateTime || ""
                        })""")
                        language = str(page_language.get("lang", "")).strip().lower()
                        if language and not language.startswith("id"):
                            excerpt = " ".join(
                                str(page_language.get("text", "")).split()
                            )[:120]
                            print(
                                f"[news] Peringatan: bahasa artikel bukan Indonesia "
                                f"(lang={language!r}, teks={excerpt!r}); dilewati."
                            )
                            continue
                        if not _published_date_is_recent(page_language.get("published")):
                            print(
                                f"[news] Peringatan: artikel lebih lama dari 7 hari "
                                f"(terbit={page_language.get('published')!r}); dilewati."
                            )
                            continue
                    except PlaywrightTimeoutError as error:
                        print(f"[news] Peringatan: halaman berita dilewati ({error}).")
                        continue
                    except Exception as error:
                        print(
                            f"[news] Peringatan: artikel dilewati: "
                            f"{type(error).__name__}: {error}"
                        )
                        continue

                    page.evaluate("""() => {
                        const maxOverlayHeight = window.innerHeight * 0.35;
                        for (const element of document.querySelectorAll("body *")) {
                            const style = getComputedStyle(element);
                            const height = element.getBoundingClientRect().height;
                            const zIndex = Number.parseInt(style.zIndex, 10);
                            if ((style.position === "fixed" || style.position === "sticky")
                                && zIndex > 999 && height > 0 && height < maxOverlayHeight) {
                                element.style.setProperty("display", "none", "important");
                            }
                        }
                    }""")
                    image_path = os.path.join(
                        output_dir, f"{len(created_paths) + 1:02d}_berita_{slug}.png"
                    )
                    try:
                        page.screenshot(path=image_path, type="png")
                        file_size = os.path.getsize(image_path)
                        print(f"[news] Screenshot {image_path}: {file_size} bytes")
                        if file_size < 15000:
                            os.remove(image_path)
                            print(
                                f"[news] Peringatan: screenshot terlalu kecil, "
                                f"dilewati: {article['link']}"
                            )
                            continue
                        created_paths.append(image_path)
                        if on_capture:
                            try:
                                on_capture(
                                    image_path,
                                    str(article.get("title", "Berita terbaru")),
                                    str(article["link"]),
                                )
                            except Exception as error:
                                print(
                                    f"[news] Peringatan: callback screenshot gagal: "
                                    f"{type(error).__name__}: {error}"
                                )
                    except Exception as error:
                        if os.path.exists(image_path):
                            os.remove(image_path)
                        print(
                            f"[news] Peringatan: gagal menyimpan screenshot: "
                            f"{type(error).__name__}: {error}"
                        )
            finally:
                browser.close()

        if not created_paths:
            report_failure(
                attempted_query,
                "artikel ditemukan, tetapi halaman diblokir atau screenshot tidak valid",
            )
        return created_paths
    except Exception as error:
        for path in created_paths:
            try:
                if os.path.exists(path):
                    os.remove(path)
            except OSError as cleanup_error:
                print(f"[news] Peringatan: gagal membersihkan {path}: {cleanup_error}")
        report_failure(
            keyword or (query_variants[0] if "query_variants" in locals() and query_variants else ""),
            f"{type(error).__name__}: {error}",
        )
        return []
