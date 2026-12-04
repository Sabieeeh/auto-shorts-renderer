"""Capture current-news article pages as still B-roll images."""

import os
import re
import unicodedata
from typing import Any, Callable, Optional
from urllib.parse import quote, urlparse

_DIRECT_FEEDS = (
    "https://www.cnbcindonesia.com/rss",
    "https://www.cnnindonesia.com/nasional/rss",
    "https://rss.tempo.co/nasional",
    "https://www.antaranews.com/rss/terkini.xml",
)
_QUERY_STOPWORDS = {
    "ada", "akan", "atau", "bahwa", "dan", "dari", "di", "dengan", "ini",
    "itu", "ke", "karena", "para", "pada", "saat", "sebagai", "yang",
}

_TRUSTED_DOMAINS = (
    "kompas.com",
    "tempo.co",
    "detik.com",
    "cnnindonesia.com",
    "cnbcindonesia.com",
    "antara.com",
)
_TRUSTED_SOURCE_NAMES = (
    "kompas",
    "tempo",
    "detik",
    "cnn indonesia",
    "cnbc indonesia",
    "antara",
)


def _extract_keyword(transcript: str) -> str:
    hook = re.search(r"\[HOOK\s*:\s*", transcript, re.IGNORECASE)
    if hook:
        start = hook.end()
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
        source = transcript[start:end]
    else:
        source = next((line for line in transcript.splitlines() if line.strip()), "")

    source = re.sub(r"<[^>]*>|\[[^\]]*\]", " ", source)
    source = source.replace("_", " ")
    source = re.sub(r"[^\w\s]", " ", source, flags=re.UNICODE)
    return " ".join(source.split())[:160].strip()


def _slug_keyword(keyword: str) -> str:
    normalized = unicodedata.normalize("NFKD", keyword).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "_", normalized.lower()).strip("_")
    return slug[:80].rstrip("_") or "berita"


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
        trusted = (
            any(
                hostname == domain or hostname.endswith(f".{domain}")
                for hostname in hostnames
                for domain in _TRUSTED_DOMAINS
            )
            or any(name in str(source_name).lower() for name in _TRUSTED_SOURCE_NAMES)
        )
        return (0 if trusted else 1, index)

    ranked = sorted(enumerate(entries), key=priority)
    return [entry for _, entry in ranked]


def _article_matches_keyword(entry: Any, keyword: str) -> bool:
    tokens = {
        token.lower()
        for token in re.findall(r"\w+", keyword, flags=re.UNICODE)
        if len(token) > 2 and token.lower() not in _QUERY_STOPWORDS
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
            headers={"User-Agent": "Mozilla/5.0 (compatible; auto-shorts-renderer/1.0)"},
            timeout=20,
        )
        content = response.content
        print(
            f"[news] RSS {label}: status HTTP {response.status_code}, "
            f"ukuran {len(content)} bytes"
        )
        response.raise_for_status()
        parsed = feedparser.parse(content)
        if getattr(parsed, "bozo", False):
            print(
                f"[news] Peringatan: RSS {label} gagal diparse: "
                f"{getattr(parsed, 'bozo_exception', 'kesalahan format')}"
            )
        return list(getattr(parsed, "entries", []))
    except Exception as error:
        print(f"[news] Peringatan: RSS {label} gagal: {type(error).__name__}: {error}")
        return []


def capture_news_screenshots(
    transkrip_path: str,
    output_dir: str,
    max_images: int = 2,
    on_capture: Optional[Callable[[str, str, str], None]] = None,
) -> list[str]:
    created_paths: list[str] = []
    try:
        with open(transkrip_path, encoding="utf-8-sig") as transcript_file:
            keyword = _extract_keyword(transcript_file.read())
        if not keyword:
            print("[news] Peringatan: kata kunci berita tidak ditemukan di transkrip.")
            return []

        print(f"[news] Query berita: {keyword}")
        bing_url = (
            "https://www.bing.com/news/search?q="
            f"{quote(keyword, safe='')}&format=rss"
        )
        google_url = (
            "https://news.google.com/rss/search?q="
            f"{quote(keyword, safe='')}&hl=id&gl=ID&ceid=ID:id"
        )
        entries = _fetch_feed(bing_url, "Bing News")
        articles = [entry for entry in entries if entry.get("link") and entry.get("title")]
        if not articles:
            entries = _fetch_feed(google_url, "Google News")
            articles = [
                entry for entry in entries
                if entry.get("link") and entry.get("title")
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
                    and _article_matches_keyword(entry, keyword)
                )
            articles = direct_entries
        articles = _prioritize_entries(articles)
        if not articles:
            print(f"[news] Peringatan: tidak ada berita ditemukan untuk '{keyword}'.")
            return []

        from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
        from playwright.sync_api import sync_playwright

        os.makedirs(output_dir, exist_ok=True)
        slug = _slug_keyword(keyword)
        image_limit = max(0, min(max_images, 2))
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                page = browser.new_page(viewport={"width": 1080, "height": 1350})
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
                        page.locator("h1").first.wait_for(state="visible", timeout=10000)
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
                        if file_size < 25000:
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
            print(f"[news] Peringatan: tidak ada screenshot berita valid untuk '{keyword}'.")
        return created_paths
    except Exception as error:
        for path in created_paths:
            try:
                if os.path.exists(path):
                    os.remove(path)
            except OSError as cleanup_error:
                print(f"[news] Peringatan: gagal membersihkan {path}: {cleanup_error}")
        print(f"[news] Peringatan: gagal mengambil tangkapan layar berita: {error}")
        return []
