import json
import os
import re
import urllib.request
from datetime import datetime
from agent_hunter import run_hunter
from agent_copywriter import run_copywriter

def validate_script(script_text: str) -> tuple[bool, str]:
    lines = [line.strip() for line in script_text.strip().split("\n") if line.strip()]
    if len(lines) != 9:
        return False, f"Jumlah baris harus tepat 9, hasil saat ini {len(lines)} baris."
    
    words = script_text.split()
    if not (100 <= len(words) <= 125):
        return False, f"Jumlah kata harus 100-125 kata, hasil saat ini {len(words)} kata."
    
    digits = re.findall(r"\d+", script_text)
    if digits:
        return False, f"Ditemukan angka digit terlarang untuk TTS: {digits}. Eja semua angka menjadi huruf!"
    
    return True, "OK"

def send_telegram_approval(draft_id: str, brief: dict, copy_data: dict):
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]
    product = brief["selected_product"]
    
    message = (
        f"🚀 *DRAF AFFILIATE HARIAN ({draft_id})*\n\n"
        f"📦 *Produk:* {product['nama_produk']}\n"
        f"🎯 *Angle:* {brief['angle_cerita']}\n"
        f"🔗 *Link:* {product['link_afiliat']}\n\n"
        f"🎬 *NASKAH SHORTS (9 BARIS):*\n"
        f"```\n{copy_data['shorts_script']}\n```\n\n"
        f"📱 *CAPTION IG (Trigger: {product['kata_kunci_dm']}):*\n"
        f"{copy_data['ig_caption']}\n"
    )
    
    keyboard = {
        "inline_keyboard": [
            [
                {"text": "✅ Approve & Render", "callback_data": f"approve_{draft_id}"},
                {"text": "🔄 Ganti Produk", "callback_data": f"reroll_{draft_id}"}
            ]
        ]
    }
    
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = json.dumps({
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "Markdown",
        "reply_markup": keyboard
    }).encode("utf-8")
    
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as resp:
        return resp.read().decode("utf-8")

def main():
    os.makedirs("queue", exist_ok=True)
    draft_id = datetime.now().strftime("%Y%m%d")
    
    print("[1/3] Agent Hunter mencari produk & angle...")
    brief = run_hunter()
    
    print("[2/3] Agent Copywriter menyusun naskah & melakukan QC...")
    revision_notes = ""
    copy_data = {}
    
    for attempt in range(1, 4):
        copy_data = run_copywriter(brief, revision_notes)
        is_valid, reason = validate_script(copy_data["shorts_script"])
        if is_valid:
            print(f"QC Lolos pada percobaan ke-{attempt}!")
            break
        print(f"QC Gagal (percobaan {attempt}): {reason}. Mengulang...")
        revision_notes = reason
    else:
        raise RuntimeError(f"Gagal memenuhi aturan QC setelah 3 percobaan: {reason}")
    
    output_file = f"queue/draft_{draft_id}.json"
    full_payload = {"draft_id": draft_id, "brief": brief, "copy": copy_data, "status": "PENDING"}
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(full_payload, f, ensure_ascii=False, indent=2)
    
    print("[3/3] Mengirim draf ke Telegram @sabihnu_bot...")
    send_telegram_approval(draft_id, brief, copy_data)
    print("Selesai! Cek Telegram Anda.")

if __name__ == "__main__":
    main()
