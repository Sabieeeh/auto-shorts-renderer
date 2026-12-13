import csv
import json
import os
from datetime import datetime
from anthropic import Anthropic

def run_hunter(csv_path: str = "marketing_agents/products.csv") -> dict:
    client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    
    with open(csv_path, mode="r", encoding="utf-8") as f:
        products = list(csv.DictReader(f))
    
    today_str = datetime.now().strftime("%Y-%m-%d (%A)")
    prompt = f"""Hari ini tanggal {today_str}. Kamu adalah Product & Trend Hunter untuk kanal 'Sabih NU' (kreator edukasi budaya, travel lapangan/Baduy, komuter Jakarta, dan ulasan praktis).

Pilih SATU produk paling relevan dari daftar berikut untuk dipromosikan hari ini lewat YouTube Shorts dan Instagram Reels:
{json.dumps(products, ensure_ascii=False, indent=2)}

Kembalikan output HANYA berupa objek JSON valid (tanpa teks pembuka, penutup, atau markdown ```json) dengan kunci:
- "selected_product": objek produk yang dipilih persis seperti di daftar
- "angle_cerita": sudut pandang masalah nyata sehari-hari yang memicu penonton butuh produk ini (bukan hard-selling)
- "hook_idea": ide kalimat pembuka 3 detik pertama yang bikin penasaran"""

    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1024,
        temperature=0.7,
        messages=[{"role": "user", "content": prompt}],
    )
    
    raw_text = response.content[0].text.strip()
    if raw_text.startswith("```"):
        raw_text = raw_text.split("```")[1].lstrip("json").strip()
    return json.loads(raw_text)
