# CLAUDE.md — remotion_studio (gaya editorial gelap)

Berlaku untuk SEMUA agen (Claude Code, Cline, Copilot Agent). Baca sebelum mengubah apa pun.

## Zona terlarang (jangan diubah tanpa diminta eksplisit)
- `cloudflare_worker.js`, `clipper_pipeline.py`, skema `clipper_state.json`, `plan_state.json`, `clip_labels.json`
- Alur persetujuan Telegram. Semua pekerjaan studio hanya di folder `remotion_studio/`.

## Token desain (jangan tulis nilai di luar `theme.ts`)
- Latar arang `#1E1F1B` | kertas krem `#E5DEC9` | aksen bata `#C85A32`
- Font: judul Anton, teks Special Elite (via `@remotion/google-fonts`, fallback Impact / Courier New)
- Format utama: Short 1080x1920, 30 fps. Zona aman: sisi bawah 25% dan sisi kanan 12% dipakai UI YouTube dan subtitle, jangan taruh elemen di sana.

## Aturan animasi
- Semua gerak memakai `spring` dari `SPRING` di `theme.ts` atau `interpolate` dengan `clamp`. Tidak ada angka ajaib.
- Durasi baku: masuk `T.enter` (12 frame), keluar `T.exit` (8 frame), stempel `T.stamp` (10 frame), gambar garis `T.draw` (14 frame).
- Maksimal 2 elemen overlay aktif bersamaan. Setiap elemen memakai jangkar dari `anchors.ts`, bukan koordinat piksel.
- Dilarang: `CameraMotionBlur` sepanjang video (hanya boleh di transisi pendek), rotoscoping video, pustaka berat baru.

## Komponen (tiru pola `ExampleScene.tsx`, jangan menciptakan ulang)
`NewsCard`, `StatCard` (angka besar), `Stamp`, `BrushStrike` (`StrikeLine`), `FocusCircle`. Studio hanya merender LAPISAN OVERLAY (transparan); footage, VO, dan subtitle tetap urusan pipeline lama. Adegan baru = isi JSON di `scenes/`, bukan menulis TSX baru.

## Sebelum menyatakan selesai (wajib)
1. Bangun proyek uji di /tmp (lihat langkah uji di PR), bukan di repo.
2. `npx remotion still src/index-studio.ts StudioOverlay out/still-<id>.png --props=src/studio/scenes/kebakaran.json --frame=<frame kunci>` untuk tiap adegan, lalu periksa gambarnya: tidak ada teks terpotong, tidak ada elemen bertabrakan, tidak masuk zona aman.
3. Laporkan file yang diubah. Jangan merge ke `main` sebelum smoke test lolos.

## Variasi wajib
Jangan ulang posisi, kemiringan, atau arah masuk kartu yang sama pada dua adegan berurutan. Pakai `anchor` (tl/tc/tr), `from` (top/left/right/bottom), `rotate`, dan `width` di JSON. Data berupa angka tunggal memakai `stat`, bukan `card`.
