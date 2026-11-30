import os
import time
import json
import requests

CACHE_FILE = "/tmp/pixabay_cache.json"
PIXABAY_API_KEY = os.environ.get("PIXABAY_API_KEY", "").strip()

def _load_cache():
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r") as f:
                return json.load(f)
        except Exception:
            pass
    return {}

def _save_cache(cache):
    with open(CACHE_FILE, "w") as f:
        json.dump(cache, f)

def download_pixabay_video(query: str, output_dir: str, per_page: int = 1) -> list:
    """Mencari video di Pixabay dan mengunduhnya ke direktori lokal dengan cache 24 jam."""
    if not PIXABAY_API_KEY:
        print("[Pixabay] API key tidak ditemukan. Lewati.")
        return []

        query = query.strip()
    if not query:
        return []

    # Pixabay API: per_page WAJIB 3-200. Kita izinkan caller minta 1,
    # tapi clamp nilai ke API dan slice hasil di sisi klien.
    requested = max(1, int(per_page))
    api_per_page = max(3, min(200, requested))

    # Membersihkan query: hilangkan tanda baca, ambil maksimal 2 kata pertama
    import re
    clean_query = re.sub(r'[^\w\s]', '', query) # Hapus koma/tanda baca
    query = " ".join(clean_query.split()[:2])  # Ambil 2 kata pertama saja
    print(f"[Pixabay] Query dibersihkan menjadi: '{query}'")

    cache = _load_cache()
    now = time.time()
    cache_key = query.lower()
    
    # Cek cache (berlaku 24 jam = 86400 detik)
    if cache_key in cache and (now - cache[cache_key]["time"]) < 86400:
        print(f"[Pixabay] Menggunakan cache untuk '{query}'")
        return cache[cache_key]["paths"]

    url = "https://pixabay.com/api/videos/"
    params = {
        "key": PIXABAY_API_KEY,
        "q": query,
        "lang": "id",
        "per_page": api_per_page,   # ← 3..200, sesuai batas API
        "min_width": 1280,
        "safesearch": "true",
        "order": "popular",
    }

    try:
        resp = requests.get(url, params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        time.sleep(1.0) # Jeda aman antar request
    except requests.RequestException as e:
        print(f"[Pixabay] Gagal mencari video untuk '{query}': {e}")
        return []

        downloaded_paths = []
    hits = data.get("hits", [])[:requested]   # ← batasi di klien
    if not hits:
        print(f"[Pixabay] Tidak ada hasil untuk '{query}'.")
        cache[cache_key] = {"time": now, "paths": []}
        _save_cache(cache)
        return []

    os.makedirs(output_dir, exist_ok=True)

    for i, hit in enumerate(hits):
        video_info = hit.get("videos", {})
        video_variant = video_info.get("large") or video_info.get("medium") or video_info.get("small")
        if not video_variant or "url" not in video_variant:
            continue

        video_url = video_variant["url"]
        video_id = hit.get("id", i)
        safe_query = "".join(c if c.isalnum() else "_" for c in query)[:30]
        filename = f"pixabay_{safe_query}_{video_id}.mp4"
        filepath = os.path.join(output_dir, filename)

        if os.path.exists(filepath):
            downloaded_paths.append(filepath)
            continue

        print(f"[Pixabay] Mengunduh: {filename}...")
        try:
            vid_resp = requests.get(video_url, stream=True, timeout=120)
            vid_resp.raise_for_status()
            with open(filepath, "wb") as f:
                for chunk in vid_resp.iter_content(chunk_size=1024 * 1024):
                    if chunk:
                        f.write(chunk)
            downloaded_paths.append(filepath)
            print(f"[Pixabay] ✅ Berhasil diunduh: {filename}")
        except requests.RequestException as e:
            print(f"[Pixabay] ❌ Gagal mengunduh {filename}: {e}")

    # Simpan ke cache
    cache[cache_key] = {"time": now, "paths": downloaded_paths}
    _save_cache(cache)
    
    return downloaded_paths
