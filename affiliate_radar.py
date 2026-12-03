import os
import json
import time
import html
import requests
from datetime import datetime, timezone
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

CHANNEL_ID = "UC41m1aVCAnY6k1HNlOJQfBQ"
TELEGRAM_TOKEN = os.environ["TG_AFFILIATE_TOKEN"].strip()
TELEGRAM_CHAT_ID = (os.environ.get("TG_CHAT_ID") or os.environ.get("TELEGRAM_CHAT_ID", "")).strip()
TOKEN_INFO = json.loads(os.environ["YT_TOKEN_JSON"])

TARGET_PRIORITAS = ["DsHK5UGX-kM", "jiKfGhHqfkQ", "DY38bgVOjlA", "w1YX7ITTLiU", "vktJSJxsF2c"]
JUMLAH_TAMPIL = 10               # Menampilkan Top 10 video aktif di Telegram
MAX_KOMENTAR_BARU_PER_JALAN = 5  # Batas aman anti-spam komentar baru per eksekusi

# Urutan prioritas katalog (kategori spesifik ditaruh di atas agar menang saat skor kata kunci seri)
KATALOG = [
    {
        "produk": "1.5x1.5m Fire Blanket Pemadam Api Fiberglass (Komisi XTRA)",
        "komisi": 13175,
        "keywords": ["kebakaran", "tungku", "api", "cipaler", "hangus", "terbakar", "dapur", "hawu"],
        "komentar": (
            "Pelajaran penting buat keamanan dapur di rumah: selalu sedia selimut pemadam api (fire blanket) "
            "sebelum api telanjur membesar. Produk terkurasi bisa dicek di ikon keranjang pojok kiri bawah layar ya."
        )
    },
    {
        "produk": "Ikat Kepala / Syal Tenun Khas Baduy Asli (Komisi XTRA)",
        "komisi": 7000,
        "keywords": ["tenun", "paku", "semen", "bangun ulang", "bambu", "iket", "kain", "warisan"],
        "komentar": (
            "Kearifan lokal yang luar biasa. Buat yang mau ikut melestarikan kerajinan tenun khas Baduy atau "
            "perlengkapan lapangan, rekomendasi produknya sudah saya sematkan di keranjang belanja pojok kiri bawah."
        )
    },
    {
        "produk": "Sandal Gunung Trekking Anti Slip Outdoor (Komisi XTRA)",
        "komisi": 14000,
        "keywords": ["jalan", "kaki", "trekking", "jalur", "bukit", "perjalanan", "wisata", "sandal", "alas kaki"],
        "komentar": (
            "Medan tanah dan bebatuan menuju pedalaman butuh alas kaki serta perlengkapan yang kuat dan anti selip. "
            "Rekomendasi perlengkapan trekking pilihan ada di keranjang pojok kiri bawah ya."
        )
    },
    {
        "produk": "HL Madu Asli Hutan Honey Life 650ml + Nutrifarm 500ml (Komisi XTRA)",
        "komisi": 23600,
        "keywords": [
            "madu", "kdm", "dedi mulyadi", "rumah gratis", "adat baduy",
            "tolak bantuan", "menolak bantuan", "stamina", "kanekes"
        ],
        "komentar": (
            "Stamina warga saat beraktivitas di alam tetap terjaga salah satunya berkat madu hutan murni "
            "tanpa campuran. Rekomendasi madu hutan asli berkualitas bisa dicek di ikon keranjang pojok kiri bawah layar ya."
        )
    }
]


def kirim_telegram(teks: str) -> None:
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        raise ValueError("TG_AFFILIATE_TOKEN atau TELEGRAM_CHAT_ID belum terpasang di GitHub Secrets.")

    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"

    # Pecah pesan otomatis jika mendekati batas 4096 karakter Telegram
    bagian = []
    buffer = ""
    for blok in teks.split("\n\n"):
        if len(buffer) + len(blok) + 2 > 3800:
            bagian.append(buffer.strip())
            buffer = blok + "\n\n"
        else:
            buffer += blok + "\n\n"
    if buffer.strip():
        bagian.append(buffer.strip())

    for idx, chunk in enumerate(bagian, 1):
        resp = requests.post(
            url,
            json={
                "chat_id": TELEGRAM_CHAT_ID,
                "text": chunk,
                "parse_mode": "HTML",
                "disable_web_page_preview": True
            },
            timeout=20
        )
        if resp.status_code != 200:
            raise RuntimeError(f"Gagal kirim Telegram bagian {idx} ({resp.status_code}): {resp.text}")
        if len(bagian) > 1:
            time.sleep(1)

    print(f"📲 Laporan berhasil dikirim ke Telegram ({len(bagian)} pesan)!")


def get_yt():
    creds = Credentials.from_authorized_user_info(
        TOKEN_INFO,
        scopes=["https://www.googleapis.com/auth/youtube.force-ssl"]
    )
    if not creds.valid and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    return build("youtube", "v3", credentials=creds)


def sudah_ada_komentar_keranjang(yt, video_id: str) -> bool:
    try:
        res = yt.commentThreads().list(part="snippet", videoId=video_id, maxResults=30).execute()
        for item in res.get("items", []):
            snip = item["snippet"]["topLevelComment"]["snippet"]
            author_id = snip.get("authorChannelId", {}).get("value", "")
            text_old = snip.get("textOriginal", "").lower()
            if author_id == CHANNEL_ID and "keranjang" in text_old:
                return True
    except HttpError:
        return True
    return False


def main():
    yt = get_yt()

    # Pindai 50 upload terbaru + 5 video prioritas
    pl = yt.playlistItems().list(
        part="contentDetails",
        playlistId="UU" + CHANNEL_ID[2:],
        maxResults=50
    ).execute()
    recent_ids = [i["contentDetails"]["videoId"] for i in pl.get("items", [])]
    all_ids = list(dict.fromkeys(TARGET_PRIORITAS + recent_ids))[:50]

    vids = yt.videos().list(part="snippet,statistics", id=",".join(all_ids)).execute().get("items", [])

    now = datetime.now(timezone.utc)
    hasil = []

    for v in vids:
        vid_id = v["id"]
        title = v["snippet"]["title"]
        desc = v["snippet"].get("description", "")
        pub_dt = datetime.fromisoformat(v["snippet"]["publishedAt"].replace("Z", "+00:00"))
        jam = max((now - pub_dt).total_seconds() / 3600.0, 1.0)
        views = int(v.get("statistics", {}).get("viewCount", 0))
        vpj = round(views / jam, 1)
        teks = f"{title} {desc}".lower()

        best_item, best_skor = None, 0
        for item in KATALOG:
            skor = sum(1 for kw in item["keywords"] if kw in teks)
            if skor > best_skor:
                best_skor = skor
                best_item = item

        if best_item and best_skor >= 1:
            hasil.append({
                "id": vid_id,
                "judul": title,
                "views": views,
                "vpj": vpj,
                "produk": best_item["produk"],
                "komentar": best_item["komentar"]
            })

    if not hasil:
        kirim_telegram("ℹ️ <b>Radar Afiliasi:</b> Belum ada video yang cocok dengan kata kunci katalog.")
        return

    hasil.sort(key=lambda x: x["vpj"], reverse=True)

    komentar_baru = []
    status_map = {}

    # Sebar kuota 5 komentar baru ke video teratas yang belum memiliki komentar keranjang
    for r in hasil:
        if sudah_ada_komentar_keranjang(yt, r["id"]):
            status_map[r["id"]] = "✅ Sudah ada komentar"
        elif len(komentar_baru) < MAX_KOMENTAR_BARU_PER_JALAN:
            try:
                yt.commentThreads().insert(
                    part="snippet",
                    body={
                        "snippet": {
                            "videoId": r["id"],
                            "topLevelComment": {
                                "snippet": {
                                    "textOriginal": r["komentar"]
                                }
                            }
                        }
                    }
                ).execute()
                status_map[r["id"]] = "🆕 Komentar terkirim (Tap Pin!)"
                komentar_baru.append(r)
                time.sleep(4)
            except HttpError as e:
                status_map[r["id"]] = f"⚠️ Gagal ({e.resp.status})"
        else:
            status_map[r["id"]] = "⏳ Antre berikutnya"

    top_list = hasil[:JUMLAH_TAMPIL]
    pesan = [f"🎯 <b>RADAR AFILIASI HARIAN (TOP {len(top_list)} VIDEO AKTIF)</b>\n"]

    top_ids = set()
    for idx, r in enumerate(top_list, 1):
        top_ids.add(r["id"])
        pesan.append(
            f"{idx}. <b>{html.escape(r['judul'][:46])}</b>\n"
            f"   📈 {r['views']:,} views ({r['vpj']} views/jam)\n"
            f"   🛒 <code>{html.escape(r['produk'])}</code>\n"
            f"   💬 {status_map.get(r['id'], '')}\n"
            f"   🔗 https://youtu.be/{r['id']}\n"
        )

    tambahan = [r for r in komentar_baru if r["id"] not in top_ids]
    if tambahan:
        pesan.append("<b>🆕 VIDEO PERINGKAT #11+ YANG BARU DIKOMENTARI:</b>\n")
        for r in tambahan:
            pesan.append(
                f"• <b>{html.escape(r['judul'][:46])}</b> ({r['vpj']} views/jam)\n"
                f"  🛒 <code>{html.escape(r['produk'])}</code>\n"
                f"  🔗 https://youtu.be/{r['id']}\n"
            )

    laporan = "\n".join(pesan)
    print(laporan)
    kirim_telegram(laporan)


if __name__ == "__main__":
    main()
