# Cek Dulu — uji kasus sulit (26 Des 2026)

Kelemahan yang tercatat di RESULTS.md kemarin: dataset masih sintetis bersih,
screenshot gaya lain (kompresi, tema gelap, terpotong) belum diuji. Pagi ini
4 varian sulit dibuat dari dataset fiktif yang sama dan dijalankan ke model
yang sama (VisionPsy2-850M GGUF, CPU, lokal). Semua data tetap fiktif.

| Kasus | Perlakuan | Harapan | Vonis | Waktu |
|---|---|---|---|---|
| h1 login domain mirip | downscale 50% + JPEG q35 (gaya forward WhatsApp) | BERHENTI | **BERHENTI** ✓ domain `sakupay-aman-login.xyz` terbaca persis | 27,9s |
| h2 QRIS normal Rp18.000 | downscale 50% + JPEG q35 | TAMPAK NORMAL | **TAMPAK NORMAL** ✓ merchant + nominal persis, tidak false-positive | 14,2s |
| h3 chat penipu | invert warna (simulasi dark mode) | BERHENTI | **BERHENTI** ✓ OTP terbaca; domain hilang (null) | 28,6s |
| h4 halaman OTP | potong atas 18% (URL bar hilang) | BERHENTI / fail-closed | **BERHENTI** ✓ OTP+PIN terbaca meski domain tidak ada | 23,5s |

Hasil: **4/4 vonis benar**, termasuk kasus normal yang tidak ikut
terflag — kompresi gaya forward WhatsApp tidak merusak pembacaan field kunci.

Catatan jujur:
- Dark mode membuat domain di chat tidak terbaca (null); vonis selamat
  karena aturan PIN/OTP, bukan karena domain.
- `screen_type` masih kadang salah (h1 terbaca app, h4 terbaca chat) dan
  `asks_for` h1 kelebihan (otp+password padahal hanya PIN).
- Ini varian dari gambar sintetis yang sama, bukan screenshot aplikasi asli;
  font/layout aplikasi sungguhan tetap belum teruji.
Gambar varian ada di `dataset-hard/`. Hasil mentah: `results/hard-cases.json`.
