import json
import os
from anthropic import Anthropic

def run_copywriter(brief: dict, revision_notes: str = "") -> dict:
    client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    product = brief["selected_product"]
    
    revision_block = ""
    if revision_notes:
        revision_block = f"\nCATATAN REVISI WAJIB DIPATUHI:\n{revision_notes}\n"

    prompt = f"""Kamu adalah penulis naskah narasi dokumenter pendek untuk kreator 'Sabih NU' (pemandu lapangan & edukator budaya Suku Baduy di Lebak, Banten).

TUGAS:
Buat naskah video pendek berdurasi empat puluh detik yang membahas fakta budaya, aturan adat, atau realita perjalanan di wilayah Baduy, lalu di bagian akhir menyambungkannya secara natural ke produk berikut:
- Produk: {product['nama_produk']}
- Keunggulan: {product['keunggulan_utama']}
- Manfaat Lapangan: {product['target_masalah']}
- Kata Kunci DM IG: {product['kata_kunci_dm']}
{revision_block}

GAYA BAHASA & TONE WAJIB (SANGAT PENTING):
- Gunakan sudut pandang orang pertama ("saya") layaknya jurnalis lapangan atau pemandu yang sering keluar masuk Kanekes, Ciboleger, dan Cibeo.
- Bahasa Indonesia lugas, membumi, informatif, dan berwibawa—seperti sedang bercerita langsung ke penonton.
- HARAM menggunakan kata-kata iklan murahan seperti: "solusinya sederhana", "tidak pernah mengecewakan", "raib dalam sekali hilang", "beli sekarang", "buruan", atau kalimat terjemahan kaku.
- Baris satu sampai enam HARUS 100% berisi fakta unik adat Baduy atau pengalaman jalur trekking (JANGAN sebut produk sama sekali di baris satu sampai enam).
- Baris tujuh dan delapan barulah menyambungkan cerita lapangan tadi dengan perlengkapan yang biasa saya bawa.

CONTOH GAYA NASKAH YANG BENAR (TIRU RITME & KEDALAMAN INFONYA):
Di wilayah Baduy Dalam, seluruh tamu luar dilarang keras memakai alas kaki apa pun saat melintas di tanah adat.
Aturan pikukuh ini dijaga ketat demi menghormati alam dan menjaga kesucian tanah leluhur di Cibeo dan Cikertawana.
Namun sebelum masuk gerbang perbatasan di Ciboleger, jalur berbatu dan tanjakan tanah merah saat hujan sangat licin.
Banyak pendaki pemula terpeleset karena hanya memakai sandal jepit tipis yang tidak punya daya cengkeram kuat.
Perjalanan menuju perkampungan Baduy juga memakan waktu berjam-jam melewati sungai berbatu dan perbukitan terjal.
Karena itu, pemilihan perlengkapan sebelum memasuki batas wilayah adat sangat menentukan keselamatan langkah kaki Anda.
Untuk jalur luar sebelum melepas alas kaki di perbatasan, saya selalu mengandalkan sandal gunung anti selip yang tahan air ini.
Solnya empuk menopang kaki di jalan berbatu dan tetap ringan dibawa masuk ke dalam tas saat memasuki kawasan adat.
Cek detail sandal lapangan andalan saya lewat ikon keranjang di pojok kiri bawah layar sebelum berangkat perjalanan.

ATURAN TEKNIS MUTLAK (WAJIB DIPATUHI 100%):
1. Tepat 9 baris kalimat (pisahkan dengan karakter newline \\n).
2. Total panjang seluruh 9 baris WAJIB antara 100 hingga 125 kata.
3. DILARANG KERAS menggunakan angka digit (0-9). Semua angka dan satuan WAJIB dieja menjadi huruf (contoh: 'lima puluh', 'dua belas jam', 'seratus tiga puluh lima sentimeter').
4. Baris ke-9 WAJIB mengarahkan penonton klik ikon keranjang di pojok kiri bawah layar.

Kembalikan output HANYA berupa objek JSON valid (tanpa teks pembuka, penutup, atau markdown ```json) dengan kunci:
- "shorts_script": string 9 baris dipisahkan \\n
- "ig_caption": caption Instagram Reels berisi ringkasan wawasan budaya Baduy di atas, ditutup ajakan natural: "Yang mau cek perlengkapan lapangan yang biasa saya pakai, komen '{product['kata_kunci_dm']}' di bawah nanti tautannya saya kirim ke DM."
- "youtube_title": judul YouTube Shorts informatif seputar Baduy (maksimal 60 karakter, tanpa nada jualan)
- "pinned_comment": komentar sematan singkat yang mengarahkan ke keranjang kiri bawah"""

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1500,
        messages=[{"role": "user", "content": prompt}],
    )
    
    raw_text = response.content[0].text.strip()
    if raw_text.startswith("```"):
        raw_text = raw_text.split("```")[1].lstrip("json").strip()
    return json.loads(raw_text)
