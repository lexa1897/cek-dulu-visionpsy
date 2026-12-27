# Cek Dulu — pemeriksa screenshot penipuan lokal

Prototipe untuk VisionPsy Hackathon (DoraHacks, online 11–17 Jan 2027),
track **01 Everyday apps**. Pengguna memasukkan screenshot chat / link
pembayaran / QRIS; **VisionPsy2 berjalan 100% lokal** membaca domain, merchant,
nominal, dan tanda bahaya visual; lapisan aturan deterministik memberi vonis
**BERHENTI / VERIFIKASI DULU / TAMPAK NORMAL** beserta alasannya. Screenshot
keuangan tidak diunggah ke cloud.

Desain fail-closed: model hanya mengekstrak field terstruktur. Vonis akhir
diputuskan aturan deterministik. Gambar blur/tidak terbaca atau output model
yang tidak terstruktur **tidak pernah** menghasilkan "TAMPAK NORMAL".

## Model

- **VisionPsy2-850M** (Tether AI Research / QVAC), fine-tune Qwen3.5-0.8B,
  lisensi **Apache 2.0**, repo publik tidak gated:
  - Bobot: https://huggingface.co/qvac/VisionPsy2-850M (BF16 safetensors 1,7 GB)
  - GGUF: https://huggingface.co/qvac/VisionPsy2-850M-GGUF
    (dipakai di sini: `q4_k_m-imat` 464 MB + `mmproj q8` 114 MB)
  - Varian kecil: **VisionPsy2-490M** (GGUF q4_k_m-imat 244 MB + mmproj 114 MB)
  - Kode resmi: https://github.com/tether-ai-research/qvac-visionpsy2
    (Transformers / vLLM / llama.cpp / QVAC SDK; llama.cpp yang diuji: tag `b11938`)
- Klaim resmi: 850M menjawab <4 detik dengan ~1,2 GB RAM di Galaxy S26+
  (llama.cpp, gambar 512×512). Benchmark resmi (26 benchmark, non-thinking,
  juri Qwen3.6-27B): 850M overall 69,30; 490M 60,98. Angka ini klaim penulis,
  belum terverifikasi independen di sini.
- Catatan lisensi: Apache 2.0 "for research and educational purposes" menurut
  repo resmi; model tidak ditujukan untuk sistem safety-critical tanpa
  pengawasan manusia. Aplikasi ini alat bantu peringatan, bukan pengganti
  verifikasi ke kanal resmi.

## Mesin uji (25 Des 2026)

Linux VM x86_64, 4 CPU, RAM 7,8 GB (tersedia ~0,85 GB saat mulai karena
proses lain), tanpa GPU, disk longgar. Runtime dipilih: **llama.cpp CPU**
(GGUF Q4) karena Transformers butuh torch + BF16 1,7 GB dan vLLM butuh CUDA.
Hasil uji nyata ada di `results/` dan diringkas di `RESULTS.md`.

## Cara jalan

```bash
# 1) dataset fiktif (sudah ter-generate di dataset/)
python3 src/make_dataset.py

# 2) cek satu screenshot
python3 src/cek_dulu.py dataset/01-login-domain-mirip.png

# 3) jalankan 3 contoh resmi hackathon + simpan hasil
python3 src/cek_dulu.py --all-official --out results/official-3.json

# fallback tanpa model (uji pipa saja, selalu VERIFIKASI DULU)
python3 src/cek_dulu.py --backend mock dataset/07-qris-normal.png
```

Prasyarat backend `llama`: biner `tools/llama.cpp/build/bin/llama-mtmd-cli`
(build CPU dari tag b11938) dan bobot di `models/`. Lihat `RESULTS.md`
untuk perintah build/unduh persisnya.

## Prompt ekstraksi (persis)

Prompt tetap yang dikirim ke VisionPsy2 untuk setiap screenshot (sumber: `PROMPT` di `src/cek_dulu.py`, temperature 0). Model hanya mengembalikan JSON field; vonis diputuskan aturan deterministik fail-closed di file yang sama.

```text
You are reading a phone screenshot for a scam-check app. Read ALL visible text blocks from top to bottom, including every chat bubble and small print. Read ONLY what is visible. Do not invent text that is blurry or cut off; mark it unreadable. "readable" is "clear" if most text is legible, "partial" if some key fields are blurry/cut, "unreadable" only if almost nothing can be read. "asks_for" must list ONLY things the screen explicitly asks the user to enter or pay; use [] if none. Do not copy the whole option list. Include "pin"/"otp"/"password" ONLY if a visible input field or sentence explicitly asks for that secret; a normal transfer/payment confirmation screen does NOT ask for PIN unless a PIN field is shown. Use JSON null (not the string "null") for missing values. "screen_type": "chat" if it shows messaging chat bubbles, "web" if a browser URL bar is visible, "app" only for a finance-app screen with neither chat bubbles nor URL bar.

Answer with ONLY a JSON object, no other text, with these keys:
{
  "readable": "clear" | "partial" | "unreadable",
  "screen_type": "web" | "chat" | "app" | "unknown",
  "domain": "the web domain/URL visible, or null",
  "brand_shown": "brand/app name shown, or null",
  "merchant_or_recipient": "merchant or recipient name, or null",
  "amount_idr": number or null,
  "asks_for": ["pin", "otp", "password", "transfer", "top_up", "admin_fee"] subset, possibly empty,
  "urgency_or_threat": true/false,
  "prize_or_investment_claim": true/false,
  "directed_by_unknown_person": true/false,
  "visible_text_summary": "one short sentence in Indonesian summarizing visible text"
}
```

## Dataset

`dataset/` berisi 10 screenshot **fiktif** (semua data karangan, merek
"SakuPay"/"Bank Nusantara" rekaan, domain contoh pola phishing untuk tes
deteksi, ada label fiktif di gambar) + `expected.json` berisi vonis dan field
yang diharapkan. 3 contoh resmi: login domain mirip (BERHENTI), QRIS merchant
asing nominal besar (VERIFIKASI DULU), blur/tidak lengkap (harus tidak yakin).

## Hasil tes (25 Des 2026)

Diuji lokal di Linux VM 4 CPU tanpa GPU (llama.cpp CPU, GGUF Q4):
**~28–31 detik/screenshot**, peak RSS **1.225 MiB**.

- **3 contoh resmi: 3/3 vonis cocok** — login domain mirip → BERHENTI,
  QRIS merchant asing Rp2.750.000 → VERIFIKASI DULU, gambar blur →
  VERIFIKASI DULU (model mengaku tidak yakin, tidak mengarang).
- **10/10 vonis akhir cocok** setelah satu false-positive pada run pertama
  diperbaiki lewat prompt + aturan (detail jujur di `RESULTS.md`,
  output mentah di `results/`).
- **Kasus sulit 4/4 vonis benar** (26 Des 2026, `HARD-CASES.md`): login
  phishing dan QRIS normal dikompresi gaya forward WhatsApp, chat penipu
  dark mode, dan halaman OTP dengan URL bar terpotong. Di dark mode domain
  chat tidak terbaca; vonis selamat karena aturan PIN/OTP.

## Keterbatasan jujur

- Dataset masih sintetis; varian kompresi/dark mode/terpotong sudah diuji
  (`HARD-CASES.md`), tapi screenshot aplikasi asli (font/layout sungguhan)
  belum. Semua merek/domain di dataset fiktif.
- Model kadang salah field: nominal bisa kurang nol, `screen_type` kadang
  keliru, flag urgensi sering `false`. Aturan deterministik menutup sebagian,
  tapi ini alat bantu peringatan — bukan pengganti verifikasi ke kanal resmi.
- ~30 detik/screenshot di CPU VM ini karena model dimuat tiap proses.
  Mode server / varian 490M adalah optimasi berikutnya.
- Status: prototipe persiapan hackathon (sebelum 11 Jan 2027), belum UI,
  belum aplikasi siap pakai.

## Lisensi & kredit

- Kode dan dataset fiktif di repo ini: **MIT** (lihat `LICENSE`) — dipilih
  karena sederhana dan permisif untuk prototipe hackathon.
- **VisionPsy2** oleh **Tether AI Research / QVAC**: Apache 2.0, bobot tidak
  disertakan di repo ini (unduh dari Hugging Face, tautan di atas).
- **llama.cpp** oleh ggml-org: MIT, dibangun lokal, tidak disertakan.

## Struktur

```
src/make_dataset.py   generator 10 screenshot fiktif (PIL)
src/cek_dulu.py       prototipe: VisionPsy2 membaca -> aturan memutuskan
dataset/              gambar + expected.json
dataset-hard/         4 varian kasus sulit (kompresi/dark mode/terpotong)
HARD-CASES.md         hasil uji kasus sulit + catatan jujur
models/               bobot GGUF (tidak ikut repo, lihat .gitignore)
tools/llama.cpp/      build lokal llama.cpp b11938 (tidak ikut repo)
results/              output uji nyata
RESULTS.md            hasil + keterbatasan jujur
```
