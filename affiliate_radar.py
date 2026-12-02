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

# 5 video viral utama diprioritaskan agar selalu terpantau bersama 30 video terbaru
TARGET_PRIORITAS = ["DsHK5UGX-kM", "jiKfGhHqfkQ", "DY38bgVOjlA", "w1YX7ITTLiU", "vktJSJxsF2c"]

# Katalog produk Komisi XTRA & kalimat komentar kontekstual
KATALOG = [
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
    },
    {
        "produk": "1.5x1.5m Fire Blanket Pemadam Api Fiberglass (Komisi XTRA)",
        "komisi": 13175,
        "keywords": ["kebakaran", "tungku", "api", "cipaler", "hangus", "terbakar", "dapur"],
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
        "keywords": ["jalan", "kaki", "trekking", "jalur", "bukit", "perjalanan", "wisata"],
        "komentar": (
            "Medan tanah dan bebatuan menuju pedalaman butuh alas kaki serta perlengkapan yang kuat dan anti selip. "
            "Rekomendasi perlengkapan trekking pilihan ada di keranjang pojok kiri bawah ya."
        )
    }
]


def kirim_telegram(teks: str) -> None:
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        raise ValueError("TG_AFFILIATE_TOKEN atau TELEGRAM_CHAT_ID belum terpasang di GitHub Secrets.")

    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    resp = requests.post(
        url,
        json={
            "chat_id": TELEGRAM_CHAT_ID,
            "text": teks,
            "parse_mode": "HTML",
            "disable_web_page_preview": True
        },
        timeout=20
    )
    if resp.status_code != 200:
        raise RuntimeError(f"Gagal kirim Telegram ({resp.status_code}): {resp.text}")
    print("📲 Laporan berhasil dikirim ke Telegram!")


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

    # Gabungkan 5 video prioritas + 30 upload terbaru tanpa duplikat
    pl = yt.playlistItems().list(
        part="contentDetails",
        playlistId="UU" + CHANNEL_ID[2:],
        maxResults=30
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
                "komisi": best_item["komisi"],
                "komentar": best_item["komentar"]
            })

    top5 = sorted(hasil, key=lambda x: x["vpj"], reverse=True)[:5]

    if not top5:
        kirim_telegram("ℹ️ <b>Radar Afiliasi:</b> Belum ada video baru yang cocok dengan kata kunci katalog.")
        return

    pesan = ["🎯 <b>RADAR AFILIASI HARIAN (TOP 5 VIDEO AKTIF)</b>\n"]

    for idx, r in enumerate(top5, 1):
        status_komen = "✅ Sudah ada komentar"
        if not sudah_ada_komentar_keranjang(yt, r["id"]):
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
                status_komen = "🆕 Komentar terkirim (Tap Pin!)"
                time.sleep(4)
            except HttpError as e:
                status_komen = f"⚠️ Gagal komentar ({e.resp.status})"

        pesan.append(
            f"{idx}. <b>{html.escape(r['judul'][:48])}</b>\n"
            f"   📈 {r['views']:,} views ({r['vpj']} views/jam)\n"
            f"   🛒 <code>{html.escape(r['produk'])}</code>\n"
            f"   💬 {status_komen}\n"
            f"   🔗 https://youtu.be/{r['id']}\n"
        )

    laporan = "\n".join(pesan)
    print(laporan)
    kirim_telegram(laporan)


if __name__ == "__main__":
    main()
