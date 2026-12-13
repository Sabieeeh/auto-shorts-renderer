import json
import os
import urllib.request
import re
from datetime import datetime
from anthropic import Anthropic

def fetch_product_title(short_url: str) -> str:
    try:
        req = urllib.request.Request(
            short_url,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/125.0"}
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            final_url = resp.geturl()
            html = resp.read().decode("utf-8", errors="ignore")
            title_match = re.search(r"<title>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
            page_title = title_match.group(1).strip() if title_match else ""
            return f"URL: {final_url} | Title: {page_title}"
    except Exception:
        return f"URL: {short_url}"

def run_hunter(links_path: str = "marketing_agents/links.txt") -> dict:
    client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    
    with open(links_path, mode="r", encoding="utf-8") as f:
        raw_links = [line.strip() for line in f if line.strip().startswith("http")]
    
    enriched_items = []
    for link in raw_links:
        info = fetch_product_title(link)
        enriched_items.append({"link_afiliat": link, "metadata_halaman": info})
    
    today_str = datetime.now().strftime("%Y-%m-%d (%A)")
    prompt = f"""Hari ini tanggal {today_str}. Kamu adalah Product & Trend Hunter untuk kanal 'Sabih NU' (kreator edukasi budaya Baduy, travel/umrah, komuter Jakarta, dan ulasan praktis).

Berikut adalah daftar link afiliasi Shopee Komisi XTRA milik kreator beserta metadata halamannya:
{json.dumps(enriched_items, ensure_ascii=False, indent=2)}

Pilih SATU produk terbaik untuk dipromosikan hari ini. Ekstrak nama produk asli dari slug URL atau title halamannya, lalu tentukan keunggulan utama, target masalah, dan kata kunci DM Instagram (1 kata kapital).

Kembalikan output HANYA berupa objek JSON valid (tanpa markdown ```json) dengan struktur persis:
{{
  "selected_product": {{
    "nama_produk": "...",
    "keunggulan_utama": "...",
    "target_masalah": "...",
    "link_afiliat": "link asli dari daftar",
    "kata_kunci_dm": "..."
  }},
  "angle_cerita": "sudut pandang masalah nyata sehari-hari yang memicu penonton butuh produk ini",
  "hook_idea": "ide kalimat pembuka 3 detik pertama yang bikin penasaran"
}}"""

    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )
    
    raw_text = response.content[0].text.strip()
    if raw_text.startswith("```"):
        raw_text = raw_text.split("```")[1].lstrip("json").strip()
    return json.loads(raw_text)
