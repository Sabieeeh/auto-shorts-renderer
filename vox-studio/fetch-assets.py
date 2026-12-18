#!/usr/bin/env python3
"""
Sync media dari Google Drive folder ke vox-studio/public/{footage,images,audio}/.

Usage (dari repo root):
    python3 vox-studio/fetch-assets.py --folder vox-baduy-raw
    python3 vox-studio/fetch-assets.py --folder-id 1AbCdEf...

Auth: reuse GDRIVE_* env (service account JSON atau OAuth refresh token),
sama seperti pipeline inti (drive_helper.py).
"""
import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

try:
    from drive_helper import get_drive_service, find_folder, list_folder_files, download_file
except ImportError as e:
    print(f"X Gagal import drive_helper: {e}")
    sys.exit(1)

VIDEO_EXT = {'.mp4', '.mov', '.webm', '.mkv', '.m4v'}
IMAGE_EXT = {'.jpg', '.jpeg', '.png', '.svg', '.webp', '.gif'}
AUDIO_EXT = {'.mp3', '.wav', '.m4a', '.aac', '.ogg'}

def route_target(name: str, out_root: Path):
    ext = Path(name).suffix.lower()
    if ext in VIDEO_EXT:
        return out_root / 'footage' / name
    if ext in IMAGE_EXT:
        return out_root / 'images' / name
    if ext in AUDIO_EXT:
        return out_root / 'audio' / name
    return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--folder', help='Nama folder Drive (dicari via find_folder)')
    ap.add_argument('--folder-id', help='ID folder Drive langsung')
    ap.add_argument('--out', default='vox-studio/public', help='Output root')
    args = ap.parse_args()

    if not args.folder and not args.folder_id:
        print("X Harus isi --folder atau --folder-id")
        sys.exit(2)

    out_root = Path(args.out)
    for sub in ('footage', 'images', 'audio'):
        (out_root / sub).mkdir(parents=True, exist_ok=True)

    service = get_drive_service()
    if args.folder_id:
        folder_id = args.folder_id
        print(f"> Pakai folder ID: {folder_id}")
    else:
        folder = find_folder(service, args.folder)
        if not folder:
            print(f"X Folder '{args.folder}' tidak ditemukan di Drive")
            sys.exit(3)
        folder_id = folder['id']
        print(f"> Folder '{args.folder}' -> ID {folder_id}")

    files = list_folder_files(service, folder_id)
    print(f"> Total file di folder: {len(files)}")

    downloaded, skipped, failed = 0, 0, 0
    for f in files:
        name = f.get('name', '')
        target = route_target(name, out_root)
        if not target:
            skipped += 1
            continue
        try:
            download_file(service, f['id'], str(target))
            size = target.stat().st_size
            print(f"  OK {name}  ({size:,} bytes) -> {target.parent.name}/")
            downloaded += 1
        except Exception as e:
            print(f"  X {name}: {e}")
            failed += 1

    print(f"\n=== SELESAI: {downloaded} diunduh, {skipped} dilewati, {failed} gagal ===")
    if downloaded == 0 and failed == 0:
        print("X Tidak ada file media ditemukan di folder")
        sys.exit(4)
    if failed > 0:
        sys.exit(5)

if __name__ == '__main__':
    main()
