"""Capture current-news article pages as still B-roll images."""

import os
import re
import unicodedata
from typing import Any
from urllib.parse import quote, urlparse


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


def capture_news_screenshots(
    transkrip_path: str,
    output_dir: str,
    max_images: int = 2,
) -> list[str]:
    created_paths: list[str] = []
    try:
        with open(transkrip_path, encoding="utf-8-sig") as transcript_file:
            keyword = _extract_keyword(transcript_file.read())
        if not keyword:
            print("[news] Peringatan: kata kunci berita tidak ditemukan di transkrip.")
            return []

        import feedparser

        rss_url = (
            "https://www.bing.com/news/search?q="
            f"{quote(keyword, safe='')}&format=rss"
        )
        entries = _prioritize_entries(feedparser.parse(rss_url).entries)
        articles = [
            entry for entry in entries
            if entry.get("link") and entry.get("title")
        ]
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
                        try:
                            page.goto(article["link"], wait_until="networkidle", timeout=15000)
                        except PlaywrightTimeoutError:
                            page.wait_for_load_state("domcontentloaded", timeout=15000)
                            page.wait_for_timeout(3000)
                        page.locator("h1").first.wait_for(state="visible", timeout=10000)
                    except PlaywrightTimeoutError as error:
                        print(f"[news] Peringatan: halaman berita dilewati ({error}).")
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
                    created_paths.append(image_path)
                    page.screenshot(path=image_path, type="png")
                    if os.path.getsize(image_path) < 25000:
                        os.remove(image_path)
                        created_paths.remove(image_path)
                        print(f"[news] Peringatan: screenshot terlalu kecil, dilewati: {article['link']}")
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
