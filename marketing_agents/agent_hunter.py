import csv
import json
import os
from datetime import datetime
from google import genai
from google.genai import types

def run_hunter(csv_path: str = "marketing_agents/products.csv") -> dict:
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    
    with open(csv_path, mode="r", encoding="utf-8") as f:
        products = list(csv.DictReader(f))
    
    today_str = datetime.now().strftime("%Y-%m-%d (%A)")
    prompt = f"""
    Hari ini tanggal {today_str}. Kamu adalah Product & Trend Hunter untuk kanal 'Sabih NU' 
    (kreator edukasi budaya, travel lapangan/Baduy, komuter Jakarta, dan ulasan praktis).
    
    Pilih SATU produk paling relevan dari daftar berikut untuk dipromosikan hari ini lewat 
    YouTube Shorts dan Instagram Reels:
    {json.dumps(products, ensure_ascii=False, indent=2)}
    
    Kembalikan output HANYA dalam format JSON valid dengan kunci:
    - "selected_product": objek produk yang dipilih persis seperti di daftar
    - "angle_cerita": sudut pandang masalah nyata sehari-hari yang memicu penonton butuh produk ini (bukan hard-selling)
    - "hook_idea": ide kalimat pembuka 3 detik pertama yang bikin penasaran
    """
    
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.7,
        ),
    )
    return json.loads(response.text)
