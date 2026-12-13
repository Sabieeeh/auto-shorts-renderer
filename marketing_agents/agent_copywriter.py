import json
import os
from anthropic import Anthropic

def run_copywriter(brief: dict, revision_notes: str = "") -> dict:
    client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    product = brief["selected_product"]
    
    revision_block = ""
    if revision_notes:
        revision_block = f"\nCATATAN REVISI WAJIB DIPATUHI:\n{revision_notes}\n"

    prompt = f"""Kamu adalah Conversion Copywriter spesialis short-form video untuk kanal 'Sabih NU'.
Buat paket naskah promosi soft-selling untuk produk berikut:
- Produk: {product['nama_produk']}
- Keunggulan: {product['keunggulan_utama']}
- Masalah yang diselesaikan: {product['target_masalah']}
- Angle Cerita: {brief['angle_cerita']}
- Ide Hook: {brief['hook_idea']}
- Kata Kunci DM IG: {product['kata_kunci_dm']}
{revision_block}

ATURAN MUTLAK NASKAH YOUTUBE SHORTS (WAJIB DIPATUHI 100%):
1. Tepat 9 baris kalimat (pisahkan dengan karakter newline \\n).
2. Total panjang seluruh 9 baris WAJIB antara 100 hingga 125 kata.
3. DILARANG KERAS menggunakan angka digit (0-9) seperti '10', '50W', atau '2026'. Semua angka dan satuan WAJIB dieja menjadi huruf (contoh: 'lima puluh watt', 'dua belas jam', 'sepuluh ribu').
4. Baris 1-2: Hook kuat berbasis masalah atau fakta mengejutkan di lapangan.
5. Baris 3-7: Cerita pengalaman praktis dan solusi nyata dari produk tanpa terdengar seperti iklan TV.
6. Baris 8: Penegasan manfaat utama.
7. Baris 9: Call-to-Action (CTA) mengarahkan penonton klik ikon keranjang di pojok kiri bawah layar sekarang sebelum kehabisan.

Kembalikan output HANYA berupa objek JSON valid (tanpa teks pembuka, penutup, atau markdown ```json) dengan kunci:
- "shorts_script": string 9 baris dipisahkan \\n
- "ig_caption": caption Instagram Reels yang memancing diskusi dan ditutup ajakan: "Komen '{product['kata_kunci_dm']}' di bawah, nanti tautannya langsung meluncur ke DM kamu."
- "youtube_title": judul YouTube Shorts SEO-friendly (maksimal 60 karakter, tanpa clickbait murahan)
- "pinned_comment": teks komentar sematan YouTube yang mengarahkan ke keranjang kiri bawah atau link deskripsi"""

    response = client.messages.create(
        model="claude-sonnet-4-5-20250929",
        max_tokens=1500,
        temperature=0.6,
        messages=[{"role": "user", "content": prompt}],
    )
    
    raw_text = response.content[0].text.strip()
    if raw_text.startswith("```"):
        raw_text = raw_text.split("```")[1].lstrip("json").strip()
    return json.loads(raw_text)
