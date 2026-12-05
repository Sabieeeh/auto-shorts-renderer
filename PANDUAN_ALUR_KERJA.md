# SOP Alur Kerja Auto Shorts Renderer

Panduan ini mengikuti perilaku kode yang aktif di `main.py`, `pipeline.py`, `clipper_pipeline.py`, `config.py`, `telegram_helper.py`, `cloudflare_worker.js`, `drive_helper.py`, `smart_parser.py`, dan `.github/workflows/render.yml`.

## 1. Mode yang tersedia

Mode input workflow di GitHub Actions saat ini: `plan`, `render`, `auto`, `edit`, `clipper`, `clipper_edit`, dan `clipper_render`. `main.py` juga menerima `clipper_plan` secara internal, tetapi pilihan itu tidak ada di form workflow.

| Mode | Fungsi aktual |
|---|---|
| `plan` | Membaca audio, transkrip, dan media; menyusun `plan_state.json`; mengirim kartu persetujuan. Tidak merender video biasa sampai ada persetujuan. |
| `render` | Membaca `plan_state.json` dan merender hasil rencana biasa. Biasanya dipicu tombol **Setuju & Render**. |
| `auto` | Menyusun rencana dan langsung menjalankan render tanpa menunggu tombol persetujuan. |
| `edit` | Menerapkan satu perintah edit pada `plan_state.json`, mengunggah state yang diperbarui, lalu mengirim ulang kartu. |
| `clipper` | Membaca satu video mentah, membuat transkrip dan rencana kliping, menyimpan `clipper_state.json`, lalu mengirim kartu kliping. Dipicu `/kliping` atau `/clipper`. |
| `clipper_edit` | Mengubah judul, konteks, atau sumber pada `clipper_state.json`, lalu mengirim ulang kartu kliping. |
| `clipper_render` | Merender state kliping dan mengunggah `Clipper_<slug_folder>.mp4`. Dipicu tombol **Render Kliping** atau `/render` bila state kliping tersedia. |

**SHORT dan LONG bukan mode input terpisah.** Untuk alur audio/B-roll, `main.py` memadatkan audio VO (kecuali saat shotlist terdeteksi), lalu memilih SHORT bila durasi VO hasil pemadatan `<= 75` detik dan LONG bila `> 75` detik. Override dapat dikirim melalui catatan `/render ... | force:long` atau `force:short` (juga dikenali bentuk `force long` dan `force short`). Config menghasilkan SHORT 1080×1920 dan LONG 1920×1080.

**Shotlist adalah cabang khusus, bukan pilihan mode workflow.** Saat berkas `.txt` di folder utama namanya mengandung `shotlist` atau `waktuvo` setelah spasi, `_`, dan `-` dihapus, cabang shotlist dipakai dalam `plan`. Kode tetap mensyaratkan audio dan berkas transkrip. Kartu shotlist yang dikirim berupa teks, bukan kartu inline persetujuan biasa. Cabang ini memperingatkan bahwa mode `auto` belum mendukung render shotlist. Untuk merender shotlist yang sudah direncanakan, pilih mode `render` langsung di GitHub Actions.

## 2. Google Drive: folder dan file

### Nama folder

- Bot mencari nama folder Drive secara persis. Gunakan nama yang sama persis dalam command Telegram.
- Rekomendasi praktis: `SABTU_01` atau `KONTEN_BADUY_2026`. Spasi masih dapat dipakai bila selalu diketik persis.
- Hindari karakter `|`: karakter itu menjadi pemisah folder dan argumen di command edit/catatan.
- Hindari dua folder dengan nama yang sama. Bila ada, helper Drive memilih yang paling baru diubah.
- File/aset diproses dari isi langsung folder proyek. Jangan mengandalkan folder bertingkat untuk aset pipeline biasa.

### Alur audio/B-roll: `plan`, `edit`, `render`, `auto`

Taruh aset di tingkat utama folder Drive:

| File | Syarat yang benar-benar dipakai kode |
|---|---|
| Audio VO | Wajib untuk `plan`/`auto`: `.mp3`, `.m4a`, atau `.wav`. Nama `vo.mp3` disarankan. Jika ada beberapa audio, kode memilih file pertama menurut urutan nama, jadi simpan hanya satu audio VO untuk menghindari salah pilih. |
| Transkrip | Wajib untuk `plan`/`auto`: nama berawalan `transkrip`, contohnya `transkrip.txt`. Pencarian memakai pola huruf kecil `transkrip*`; gunakan nama huruf kecil. Teks ini dipakai untuk alignment Whisper dan tag markup. |
| Klip B-roll | Wajib agar render biasa dapat berjalan: `.mp4` atau `.mov`. Nama deskriptif seperti `hutan_baduy.mp4` membantu pencocokan, tetapi tidak ada pola nama wajib. |
| Gambar B-roll | `.jpg`, `.jpeg`, `.png`, atau `.webp`. |
| State rencana | Dibuat dan diunggah otomatis sebagai `plan_state.json`; jangan mengganti namanya sebelum edit/render. |
| Shotlist opsional | Berkas `.txt` bernama misalnya `shotlist.txt` atau `waktu_vo.txt` dapat mengaktifkan cabang shotlist. Format baris diparse sebagai kolom waktu, VO, B-roll, overlay yang dipisah tab atau sedikitnya tiga spasi. |

Helper unduhan umum melewati nama yang diawali `output_`, `short_`, atau `long_`. Scanner B-roll juga melewati prefix `short_` dan `long_`. Untuk memastikan file bukan dianggap output, gunakan nama sumber biasa seperti `hutan_01.mp4`.

### Alur kliping: `clipper`

Di folder utama Drive, unggah:

- Tepat **satu** video sumber berekstensi `.mp4`, `.mov`, `.mkv`, atau `.webm`.
- Opsional `catatan.txt` dan/atau `konteks.txt` untuk konteks tambahan. Baris `Sumber: ...` di catatan dapat mengganti sumber default.

Pemindai mengabaikan video yang namanya diawali `Clipper_`, `Short_`, atau `Long_` (tidak membedakan kapitalisasi). Jika sesudah pengecualian jumlah video bukan tepat satu, proses berhenti dengan error. Sumber default adalah `Sumber: Instagram @dedimulyadi71`; baris `Sumber: ...` dalam catatan dapat menggantinya. Metadata dapat dibuat lewat LLM bila `USE_API` dan API key aktif, atau fallback offline. Rencana disimpan sebagai `clipper_state.json`; hasil akhir bernama `Clipper_<slug_folder>.mp4`.

Clipper mengekstrak audio mono 16 kHz, mentranskripsi audio Indonesia dengan Whisper, lalu menyelaraskan kata dan timestamp. Pemotongan membuang jeda antarkata yang lebih dari 0,75 detik dan menargetkan durasi sekitar 65 detik dengan batas kalimat. Ada sedikit toleransi karena potongan mengikuti kalimat.

### Tema yang valid

Config dan pilihan workflow menerima: `bumi`, `hutan`, `laut`, `api`, `malam`, dan `vox`. Nilai `auto` tersedia sebagai pilihan workflow dan berarti pemilihan tema dari rencana. Perintah `/tema` hanya menerima nama tema yang valid, bukan `auto`. Teks bantuan bot saat ini tidak menyebut `vox`, tetapi config dan workflow menerimanya.

## 3. Tag manual di `transkrip.txt`

Tag harus ditulis dengan nama kapital seperti di bawah. Untuk tag overlay, letakkan tag sebelum kalimat yang relevan agar kode dapat mengambil teks setelah tag sebagai anchor waktu. Parser mencari anchor di teks berikutnya (sampai 240 karakter), setelah tag dibuang. `HOOK` dan `CTA` menjadi metadata rencana, bukan overlay bertimestamp.

```text
[HOOK: BARIS PERTAMA | BARIS KEDUA]
[ROTO: TEKS ATAS | TEKS BAWAH] Kang Dedi menjelaskan aturan adat di kampung.
[KINETIC: FAKTA | ATURAN ADAT | TETAP DIJAGA] Warga menjaga aturan adat turun-temurun.
[QUOTE: KUTIPAN | Hutan ini dijaga bersama.] Tokoh itu menjelaskan hutan adat.
[CHART: 250 | KELUARGA] Sebanyak 250 keluarga tinggal di wilayah tersebut.
[CARD: DATA | 250 KELUARGA | WARGA BADUY] Sebanyak 250 keluarga tinggal di wilayah tersebut.
[DRAW: circle|LOKASI UTAMA] Rumah adat berada di sisi utara kampung.
[MAP: KANEKES] Wilayah Kanekes memiliki beberapa kampung adat.
[CTA: APA PENDAPAT ANDA?]
```

Format argumen dibatasi oleh `|`. `DRAW` menerima bentuk `circle`, `underline`, atau `arrow` sebelum pemisah label. `CHART` perlu angka positif agar dibuat. `ROTO`, `KINETIC`, `QUOTE`, `CARD`, `DRAW`, dan `MAP` dapat diabaikan parser jika argumen wajib atau teks anchor tidak ada. Tag tidak dikenal tidak didukung; isi kurung siku tetap dibuang saat teks dibersihkan.

## 4. Semua perintah Telegram yang aktif

Perintah masuk ditangani `cloudflare_worker.js`. `telegram_helper.py` bertugas mengirim pesan/kartu; ia bukan parser command. Kirim **satu command per pesan**, dengan satu spasi setelah nama command dan pemisah `|` persis seperti contoh.

### Bantuan dan alur utama

| Perintah | Fungsi |
|---|---|
| `/start` atau `/help` | Menampilkan petunjuk bot. Harus dikirim persis tanpa argumen. |
| `/render FOLDER` | Memulai proses non-auto. Di Worker, request dikirim sebagai `clipper_render`; `main.py` akan merender jika folder memiliki `clipper_state.json`, tetapi bila tidak, ia mengubahnya menjadi `plan` alur biasa. Karena itu gunakan command ini untuk memulai plan biasa, bukan untuk menyetujui render biasa. |
| `/render FOLDER | CATATAN` | Sama, dengan catatan tambahan untuk planner. Contoh: `/render SABTU_01 | force:long`. |
| `/auto FOLDER` | Plan lalu render langsung tanpa kartu approval biasa. |
| `/auto FOLDER | CATATAN` | Auto dengan catatan. Contoh: `/auto SABTU_01 | force:short`. |
| `/batal FOLDER` atau `/batal` | Mengirim pesan batal saja. Kode tidak membatalkan workflow GitHub Actions yang sudah berjalan. |
| `/kliping FOLDER` atau `/clipper FOLDER` | Menjalankan rencana kliping dari satu video dan mengirim kartu preview. |

Tidak ada command Telegram `/plan` atau `/setuju` terdaftar. Untuk memulai plan biasa gunakan `/render FOLDER`, lalu setujui dari tombol kartu.

### Koreksi rencana biasa

Semua command di bagian ini mengirim workflow `edit`, mengubah `plan_state.json`, lalu membuat kartu approval baru.

| Format | Fungsi dan contoh |
|---|---|
| `/tema FOLDER | TEMA` | Pilih tema valid. Contoh: `/tema SABTU_01 | vox`. |
| `/hook FOLDER | BARIS 1 | BARIS 2` | Ganti hook. Contoh: `/hook SABTU_01 | API MENYALA | HUTAN TERANCAM`. Gunakan `-` untuk mengosongkan hook: `/hook SABTU_01 | -`. |
| `/cta FOLDER | TEKS` | Ganti CTA. Contoh: `/cta SABTU_01 | APA YANG AKAN ANDA LAKUKAN?`. Gunakan `-` untuk mengosongkan CTA. |
| `/hapus FOLDER | NOMOR` | Hapus overlay berdasarkan urutan di kartu saat ini. Mendukung koma, spasi, dan rentang. Contoh: `/hapus SABTU_01 | 2, 4-6`. |
| `/klip FOLDER | NOMOR=NAMA_FILE` | Ganti klip untuk entri hint bernomor, atau tambah pasangan dengan trigger teks. Contoh: `/klip SABTU_01 | 1=hutan_baduy.mp4`. Beberapa perubahan dipisah titik koma: `/klip SABTU_01 | 1=hutan_baduy.mp4;2=rumah_adat.mov`. Nama dicocokkan penuh atau sebagai bagian nama file dari aset yang tersedia. |
| `/buang_klip FOLDER | NAMA1, NAMA2` | Tandai klip agar tidak dipakai dan hapus hint yang merujuk padanya. Contoh: `/buang_klip SABTU_01 | klip_buram.mp4, klip_salah.mov`. Pemisah daftar adalah koma. |

### Koreksi metadata kliping

Perintah ini hanya untuk folder yang sudah mempunyai `clipper_state.json`; masing-masing memperbarui state di Drive dan mengirim preview baru.

| Format | Fungsi dan contoh |
|---|---|
| `/judul FOLDER | BARIS 1 | BARIS 2` | Mengganti judul, maksimal dua baris; teks disimpan kapital. Contoh: `/judul KLIP_BADUY | API MENYALA | WARGA BERTAHAN`. |
| `/konteks FOLDER | TEKS KONTEKS` | Mengganti konteks. Contoh: `/konteks KLIP_BADUY | Rekaman memperlihatkan kondisi kampung setelah kebakaran.` |
| `/sumber FOLDER | TEKS SUMBER` | Mengganti label sumber. Contoh: `/sumber KLIP_BADUY | Sumber: Instagram @akuncontoh`. |

### Tombol inline pada kartu

- Kartu rencana biasa: **Setuju & Render** menjalankan mode `render`; **Susun Ulang** menjalankan mode `plan` lagi; **Batal** hanya mengirim pesan pembatalan dan tidak menjalankan workflow.
- Kartu kliping: **Render Kliping** menjalankan `clipper_render` untuk folder tersebut.
- Kartu shotlist berupa pesan teks dan tidak memiliki tombol inline.

## 5. SOP dari awal sampai hasil

### A. Video VO dengan B-roll

1. Buat satu folder proyek di Google Drive, misalnya `SABTU_01`.
2. Unggah satu VO (`vo.mp3`), satu `transkrip.txt`, dan klip/gambar B-roll ke tingkat utama folder. Pastikan setidaknya satu aset B-roll yang didukung tersedia sebelum render.
3. Opsional: tambahkan tag markup kapital ke `transkrip.txt` sebelum kalimat yang dituju.
4. Di Telegram kirim `/render SABTU_01`. Ini memicu plan untuk folder tanpa state clipper.
5. Tunggu kartu **RENCANA VIDEO SIAP DITINJAU**. Periksa durasi, tema, hook, pasangan kalimat-klip, dan overlay.
6. Bila perlu, kirim satu command koreksi per pesan, misalnya `/tema SABTU_01 | hutan` atau `/klip SABTU_01 | 1=hutan_baduy.mp4`. Tunggu kartu yang diperbarui sebelum koreksi berikutnya.
7. Pada kartu terbaru, tekan **Setuju & Render**. Tombol inilah yang memicu render state rencana biasa.
8. Setelah proses selesai, bot mengirim tautan Drive. File output bernama `Short_<topik>.mp4` atau `Long_<topik>.mp4` dan berada di folder Drive proyek.

Untuk plan dan render manual tanpa bot, workflow `render.yml` juga bisa dijalankan dari GitHub Actions dengan folder yang sama dan mode input yang sesuai. Pastikan `plan_state.json` tersedia sebelum memilih `render`.

### B. Kliping dari satu video mentah

1. Buat folder proyek, misalnya `KLIP_BADUY`.
2. Unggah tepat satu video sumber (`.mp4`, `.mov`, `.mkv`, atau `.webm`). Jangan campur video sumber kedua. Tambahkan `catatan.txt` atau `konteks.txt` jika perlu.
3. Kirim `/kliping KLIP_BADUY` (alias `/clipper KLIP_BADUY`). Tunggu proses Whisper/planner selesai.
4. Periksa preview judul, konteks, durasi, dan sumber. Koreksi bila perlu dengan `/judul`, `/konteks`, atau `/sumber`, satu per pesan.
5. Tekan **Render Kliping**, atau kirim `/render KLIP_BADUY` bila state kliping sudah ada.
6. Bot mengirim tautan Drive untuk `Clipper_klip_baduy.mp4`.

### C. Kasus shotlist

1. Sediakan audio dan `transkrip.txt` seperti alur biasa.
2. Tambahkan file `.txt` bernama mengandung `shotlist` atau `waktuvo`, lalu isi baris dengan kolom `waktu | VO | B-roll | overlay` yang dipisah tab atau sedikitnya tiga spasi; parser waktu memakai bentuk seperti `00:00-00:15`.
3. Jalankan `/render FOLDER` untuk plan. Periksa pesan **SHOTLIST SIAP DITINJAU** dan resolusi file yang dibutuhkan.
4. Kartu shotlist tidak memiliki tombol approval. Mode `auto` juga hanya memberi peringatan bahwa render shotlist belum didukung pada jalur auto. Untuk mencoba hasil, jalankan workflow manual dengan mode `render` setelah state shotlist terbentuk.

## 6. Pantangan dan kesalahan umum

- **Jangan gabungkan beberapa command dalam satu pesan.** Worker hanya memeriksa satu command yang cocok di awal teks; teks setelahnya dapat dianggap argumen, bukan command kedua.
- **Jangan mengirim `/render` ulang setelah koreksi edit biasa.** Untuk folder non-clipper, `/render` memulai plan lagi dan dapat mengganti `plan_state.json`, sehingga koreksi sebelumnya hilang. Gunakan tombol **Setuju & Render** pada kartu terbaru.
- **Jangan mengira `/render` selalu merender langsung.** Pada folder tanpa `clipper_state.json`, Worker mengirim mode `clipper_render` tetapi `main.py` mengalihkannya ke `plan`. Render alur biasa dilakukan tombol approval.
- **Jangan gunakan `/tema`, `/hook`, `/cta`, `/hapus`, `/klip`, atau `/buang_klip` pada folder clipper.** Semua command itu mengirim mode `edit` untuk `plan_state.json`, bukan metadata clipper. Untuk clipper, gunakan hanya `/judul`, `/konteks`, dan `/sumber`.
- **Jangan gunakan `/judul`/`/konteks`/`/sumber` pada folder alur biasa.** Ketiganya membutuhkan `clipper_state.json`.
- **Jangan salah ekstensi atau kapitalisasi file transkrip.** Audio harus `.mp3`, `.m4a`, atau `.wav`; file transkrip gunakan nama huruf kecil berawalan `transkrip` dan ekstensi `.txt`.
- **Jangan mengunggah banyak VO dengan nama yang membingungkan.** Kode mengambil file audio pertama setelah disortir, bukan menanyakan pilihan.
- **Jangan menjalankan render biasa tanpa aset visual.** Pipeline berhenti jika tidak menemukan B-roll yang dapat dipakai.
- **Jangan menaruh aset di subfolder Drive dengan asumsi akan dicari rekursif.** Helper Drive hanya mendaftar file langsung dalam folder proyek.
- **Jangan gunakan `|` pada nama folder atau isi yang perlu diparse sebagai satu nilai.** Simbol itu adalah pemisah argumen. Gunakan koma untuk daftar `/hapus` dan `/buang_klip`, titik koma untuk beberapa pasangan `/klip`, dan `|` untuk memisahkan bagian command sebagaimana contoh.
- **Jangan menambahkan video kedua pada folder clipper.** Video dengan prefix output memang diabaikan, tetapi setiap video lain berekstensi yang didukung dihitung sebagai kandidat sumber.
- **Jangan mengandalkan tombol batal untuk menghentikan job yang berjalan.** Callback `/batal` dan tombol batal hanya mengirim pesan; keduanya tidak membatalkan GitHub Actions.
- **Jangan menganggap semua pesan preview punya tombol.** Preview shotlist hanya teks; tombol kliping hanya merender, sedangkan kartu plan biasa menyediakan setuju, susun ulang, dan batal.

## 7. Ringkasan cepat

- Alur biasa: unggah VO + transkrip + B-roll → `/render FOLDER` → periksa kartu → koreksi satu per satu → tekan **Setuju & Render**.
- Alur kliping: unggah satu video mentah → `/kliping FOLDER` → periksa/koreksi preview → tekan **Render Kliping**.
- SHORT/LONG dipilih otomatis dari durasi VO hasil pemadatan dengan batas 75 detik.
- Folder dan file state harus dipertahankan: `plan_state.json` untuk alur biasa, `clipper_state.json` untuk kliping.
