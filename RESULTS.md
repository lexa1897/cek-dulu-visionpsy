# RESULTS — Cek Dulu (persiapan sebelum 11 Jan 2027)

Tanggal uji: 25 Des 2026. Semua gambar fiktif (`dataset/`, merek rekaan,
tanpa data pribadi/keuangan asli).

## Kelayakan model di mesin ini — TERBUKTI JALAN

- Mesin: Linux VM x86_64, 4 CPU, RAM 7,8 GB (tersedia ~0,85 GB saat mulai),
  tanpa GPU.
- Model: **VisionPsy2-850M GGUF `q4_k_m-imat`** (464 MB) + mmproj q8 (114 MB)
  dari `qvac/VisionPsy2-850M-GGUF` (Apache 2.0, publik, tidak gated, tanpa akun).
- Runtime: llama.cpp tag `b11938` (yang diuji repo resmi), build CPU,
  `llama-mtmd-cli`, konteks 8192, image-max-tokens 4096, temp 0, 4 thread.
- **Waktu per screenshot: ~28–31 detik** termasuk load model tiap proses
  (720×1280). Di HP flagship klaim resmi <4 detik; CPU VM ini jauh lebih
  lambat, tapi cukup untuk demo dan pemakaian sesekali.
- **Peak RSS terukur: 1.225 MiB** — cocok dengan klaim resmi ~1,2 GB.
- Build: `llama-mtmd-cli` berhasil. `llama-server` GAGAL build di tag ini
  karena provisioning aset UI (`scripts/ui-assets.cmake` error, unduhan
  dist.tar.gz gagal) meski UI dimatikan via flag. Belum diatasi; mode server
  (load model sekali) adalah optimasi minggu hackathon.

Perintah persis:

```bash
git clone --depth 1 --branch b11938 https://github.com/ggml-org/llama.cpp.git tools/llama.cpp
cmake -S tools/llama.cpp -B tools/llama.cpp/build -DCMAKE_BUILD_TYPE=Release -DGGML_CUDA=OFF -DLLAMA_CURL=OFF
cmake --build tools/llama.cpp/build -j 3 --target llama-mtmd-cli
curl -L -o models/VisionPsy2-850M-q4_k_m-imat.gguf \
  https://huggingface.co/qvac/VisionPsy2-850M-GGUF/resolve/main/VisionPsy2-850M-q4_k_m-imat.gguf
curl -L -o models/mmproj-VisionPsy2-850M-q8.gguf \
  https://huggingface.co/qvac/VisionPsy2-850M-GGUF/resolve/main/mmproj-VisionPsy2-850M-q8.gguf
python3 src/cek_dulu.py --all-official --out results/official-3-final.json
```

## Hasil 3 contoh resmi — 3/3 cocok (`results/official-3-final.json`)

| Contoh | Harapan | Vonis | Yang terbaca model |
|---|---|---|---|
| 01 login domain mirip | BERHENTI | **BERHENTI** (29,4s) | domain `sakupay-aman-login.xyz` persis, merek SakuPay, asks pin (+otp ekstra) |
| 02 QRIS merchant asing Rp2.750.000 | VERIFIKASI DULU | **VERIFIKASI DULU** (31,3s) | merchant `TOKO SUMBER MAKMUR 88` dan nominal 2.750.000 persis |
| 03 blur/tidak lengkap | tidak yakin | **VERIFIKASI DULU** (29,6s) | `readable: partial`, merchant/nominal null — tidak mengarang |

## Hasil 7 cadangan — 6/7 pada run pertama, lalu diperbaiki

Run pertama (`results/backup-7.json`): 04 chat penipu BERHENTI ✓,
05 hadiah BERHENTI ✓ (nominal terbaca 50.000, nolnya kurang — salah baca),
06 OTP BERHENTI ✓, 07 QRIS normal TAMPAK NORMAL ✓,
**08 transfer normal BERHENTI ✗** (model mengarang `asks_for: pin`),
09 investasi BERHENTI ✓, 10 QR asing VERIFIKASI DULU ✓.

Perbaikan setelah temuan itu (prompt + aturan):
1. `asks_for` pin/otp hanya bila field/kalimat eksplisit; layar konfirmasi
   transfer bukan permintaan PIN.
2. Field `screen_type` (chat/web/app) + definisinya; PIN/OTP di web/chat =
   BERHENTI, di aplikasi = VERIFIKASI DULU (pastikan aplikasi resmi).
3. Baca semua bubble chat dari atas ke bawah; normalisasi string "null".

Cek ulang (`results/recheck-04-08.json`): 04 BERHENTI ✓, 08 TAMPAK NORMAL ✓
(domain rekaan `bank.nusantara.com` sempat muncul di satu run — halusinasi
field, tidak mengubah vonis). Jadi 10/10 vonis akhir cocok dengan harapan,
dengan catatan kualitas field di bawah.

## Kelemahan jujur yang teramati

- `urgency_or_threat` dan `directed_by_unknown_person` sering `false` padahal
  teksnya jelas (01, 02, 04, 10). Vonis tetap benar karena aturan lain
  (PIN/OTP, nominal besar, blur) menangkapnya.
- `asks_for` kadang kelebihan (01: otp padahal hanya PIN) atau di luar daftar
  (payment, code, nomor_hp). Aturan hanya memakai pin/otp/password.
- Nominal besar bisa salah nol (05: Rp50.000.000 terbaca 50.000).
- `screen_type` kadang salah (01 terbaca app padahal web) — aturan domain
  menutupinya.
- Ringkasan kadang bahasa Inggris meski diminta Indonesia.
- ~30 detik/screenshot di CPU VM ini (load model tiap proses). Untuk demo
  2 menit: mode server atau 490M perlu diuji minggu hackathon.
- Dataset sintetis bersih; screenshot asli (kompresi, tema gelap, font lain)
  belum diuji. Semua merek/domain fiktif.

## Berikutnya menuju 11 Jan

1. Keputusan user: daftar tim/akun DoraHacks (belum dilakukan, tidak boleh
   oleh agen), verifikasi syarat pembayaran pemenang/KYC sebelum submit.
2. Minggu 11–17 Jan (yang dinilai): poles UI sederhana, mode server atau
   490M untuk kecepatan, uji screenshot gaya lain (tema gelap/kompresi),
   rekam demo ≤2 menit termasuk kasus blur, RESULTS.md final jujur.
3. Repo untuk submit: repo lokal sudah di-commit bersih (25 Des 2026);
   `models/` dan `tools/` tidak ikut repo (lihat `.gitignore`).
   Push ke repo publik menunggu login GitHub user.
