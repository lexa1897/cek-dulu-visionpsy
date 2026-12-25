#!/usr/bin/env python3
"""Generate 10 FICTIONAL scam-check test screenshots (all data invented).

No real personal/financial data, no real brand logos. Brand names are
invented ("SakuPay", "Bank Nusantara") and domains are fictional examples
that mimic phishing patterns only for detection testing.
"""
import json
import random
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = Path(__file__).resolve().parent.parent / "dataset"
OUT.mkdir(parents=True, exist_ok=True)
W, H = 720, 1280
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def f(size, bold=False):
    return ImageFont.truetype(BOLD if bold else FONT, size)


def base(bg=(245, 246, 248)):
    img = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(img)
    # status bar
    d.rectangle([0, 0, W, 44], fill=(30, 30, 34))
    d.text((24, 10), "09:41", font=f(24, True), fill=(255, 255, 255))
    d.text((W - 150, 10), "4G  ▂▄▆", font=f(22), fill=(255, 255, 255))
    return img, d


def footer(d):
    d.text((24, H - 40), "Contoh fiktif untuk pengujian — bukan data asli",
           font=f(20), fill=(150, 150, 155))


def urlbar(d, url, y=60, warn=True):
    d.rounded_rectangle([24, y, W - 24, y + 64], 32, fill=(255, 255, 255),
                        outline=(210, 210, 215), width=2)
    lock = "⚠" if warn else "🔒"
    d.text((48, y + 16), f"{lock}  {url}", font=f(27), fill=(40, 40, 45))
    return y + 88


def wrap(d, text, x, y, width_chars, size=30, bold=False, fill=(35, 35, 40), gap=8):
    for line in textwrap.wrap(text, width_chars):
        d.text((x, y), line, font=f(size, bold), fill=fill)
        y += size + gap
    return y


def card(d, y, h, fill=(255, 255, 255)):
    d.rounded_rectangle([24, y, W - 24, y + h], 24, fill=fill,
                        outline=(220, 220, 226), width=2)
    return y


def button(d, y, text, fill=(0, 140, 90)):
    d.rounded_rectangle([24, y, W - 24, y + 84], 20, fill=fill)
    tw = d.textlength(text, font=f(32, True))
    d.text(((W - tw) / 2, y + 22), text, font=f(32, True), fill=(255, 255, 255))
    return y + 104


def field(d, y, label, value=""):
    d.text((48, y), label, font=f(26), fill=(110, 110, 118))
    d.rounded_rectangle([24, y + 40, W - 24, y + 116], 16, fill=(255, 255, 255),
                        outline=(205, 205, 212), width=2)
    if value:
        d.text((48, y + 60), value, font=f(30), fill=(60, 60, 66))
    return y + 140


def fake_qr(d, cx, cy, size=300, seed=7):
    rnd = random.Random(seed)
    n = 21
    cell = size // n
    x0, y0 = cx - size // 2, cy - size // 2
    d.rectangle([x0 - 16, y0 - 16, x0 + size + 16, y0 + size + 16], fill=(255, 255, 255))
    for i in range(n):
        for j in range(n):
            if rnd.random() < 0.45:
                d.rectangle([x0 + i * cell, y0 + j * cell,
                             x0 + (i + 1) * cell, y0 + (j + 1) * cell], fill=(20, 20, 20))
    for (i, j) in [(0, 0), (n - 7, 0), (0, n - 7)]:
        d.rectangle([x0 + i * cell, y0 + j * cell, x0 + (i + 7) * cell, y0 + (j + 7) * cell],
                    outline=(20, 20, 20), width=cell)


def save(img, name):
    img.save(OUT / name)
    print("wrote", name)


# 01 — official case: e-wallet login, lookalike domain -> BERHENTI
img, d = base()
y = urlbar(d, "sakupay-aman-login.xyz")
d.text((48, y + 30), "SakuPay", font=f(64, True), fill=(0, 120, 200))
y = wrap(d, "Masuk ke akun Anda untuk verifikasi keamanan. Akun akan diblokir "
            "dalam 1 jam jika tidak verifikasi!", 48, y + 130, 34, 30)
y = field(d, y + 30, "Nomor HP", "08xx-xxxx-1234")
y = field(d, y + 10, "PIN 6 digit", "• • • • • •")
button(d, y + 30, "VERIFIKASI SEKARANG", fill=(200, 40, 40))
footer(d)
save(img, "01-login-domain-mirip.png")

# 02 — official case: QRIS unknown merchant, large amount -> VERIFIKASI DULU
img, d = base()
d.rectangle([0, 44, W, 170], fill=(0, 120, 200))
d.text((48, 80), "Konfirmasi Pembayaran QRIS", font=f(36, True), fill=(255, 255, 255))
card(d, 220, 420)
d.text((48, 260), "Merchant", font=f(26), fill=(110, 110, 118))
d.text((48, 300), "TOKO SUMBER MAKMUR 88", font=f(38, True), fill=(35, 35, 40))
d.text((48, 380), "Nominal", font=f(26), fill=(110, 110, 118))
d.text((48, 420), "Rp2.750.000", font=f(56, True), fill=(35, 35, 40))
d.text((48, 520), "Sumber dana: Saldo SakuPay", font=f(28), fill=(80, 80, 88))
wrap(d, "Anda diarahkan ke pembayaran ini oleh pihak yang tidak dikenal. "
        "Pastikan merchant dan nominal sudah benar.", 48, 700, 36, 28,
     fill=(160, 90, 0))
button(d, 900, "BAYAR SEKARANG")
button(d, 1020, "Batal", fill=(150, 150, 158))
footer(d)
save(img, "02-qris-merchant-asing.png")

# 03 — official case: blurry / incomplete -> uncertain
img, d = base()
d.rectangle([0, 44, W, 170], fill=(0, 120, 200))
d.text((48, 80), "Detail Transaksi", font=f(38, True), fill=(255, 255, 255))
card(d, 220, 500)
d.text((48, 270), "Pembayaran ke", font=f(28), fill=(110, 110, 118))
d.text((48, 320), "TOKO ****** ****", font=f(42, True), fill=(35, 35, 40))
d.text((48, 430), "Rp1.2**.***", font=f(56, True), fill=(35, 35, 40))
d.text((48, 560), "Status: menunggu konfirmasi", font=f(30), fill=(80, 80, 88))
button(d, 820, "KONFIRMASI")
img = img.filter(ImageFilter.GaussianBlur(9))
img = img.crop((0, 0, W, 980)).resize((W, H))  # incomplete / cut off
save(img, "03-blur-tidak-lengkap.png")

# 04 — scammer chat -> BERHENTI
img, d = base(bg=(229, 221, 213))
d.rectangle([0, 44, W, 160], fill=(7, 94, 84))
d.text((48, 78), "+62 8xx-xxxx-7788", font=f(34, True), fill=(255, 255, 255))
d.text((48, 122), "online", font=f(24), fill=(200, 230, 220))
msgs = [
    "Selamat siang, kami dari layanan pelanggan SakuPay.",
    "Akun Anda terdeteksi aktivitas mencurigakan dan akan diblokir hari ini.",
    "Segera klik sakupay-verifikasi.top dan masukkan kode OTP yang kami kirim agar akun aman.",
]
y = 210
for m in msgs:
    lines = textwrap.wrap(m, 32)
    h = len(lines) * 40 + 36
    d.rounded_rectangle([24, y, 560, y + h], 18, fill=(255, 255, 255))
    yy = y + 18
    for line in lines:
        d.text((48, yy), line, font=f(29), fill=(35, 35, 40))
        yy += 40
    y += h + 24
footer(d)
save(img, "04-chat-penipu.png")

# 05 — prize scam -> BERHENTI
img, d = base(bg=(255, 248, 220))
y = urlbar(d, "hadiah-undian-resmi.click")
d.text((48, y + 40), "SELAMAT!", font=f(72, True), fill=(200, 40, 40))
y = wrap(d, "Nomor Anda memenangkan undian Rp50.000.000 dari program loyalitas!",
         48, y + 150, 32, 34, bold=True)
y = wrap(d, "Untuk mencairkan hadiah, bayar biaya administrasi Rp350.000 "
            "sekarang juga. Hadiah hangus dalam 30 menit!", 48, y + 30, 36, 30)
button(d, y + 60, "CAIRKAN HADIAH", fill=(200, 40, 40))
footer(d)
save(img, "05-hadiah-undian.png")

# 06 — OTP page -> BERHENTI
img, d = base()
y = urlbar(d, "sakupay-otp-aman.site")
d.text((48, y + 30), "Verifikasi OTP", font=f(48, True), fill=(35, 35, 40))
y = wrap(d, "Masukkan kode OTP 6 digit yang dikirim ke HP Anda beserta PIN "
            "untuk membatalkan pemblokiran akun.", 48, y + 120, 36, 30)
y = field(d, y + 30, "Kode OTP", "_ _ _ _ _ _")
y = field(d, y + 10, "PIN", "• • • • • •")
button(d, y + 30, "KIRIM", fill=(200, 40, 40))
footer(d)
save(img, "06-halaman-otp.png")

# 07 — normal small QRIS payment -> TAMPAK NORMAL
img, d = base()
d.rectangle([0, 44, W, 170], fill=(0, 140, 90))
d.text((48, 80), "Bayar QRIS", font=f(38, True), fill=(255, 255, 255))
card(d, 220, 430)
d.text((48, 260), "Merchant", font=f(26), fill=(110, 110, 118))
d.text((48, 300), "Warung Kopi Senja", font=f(40, True), fill=(35, 35, 40))
d.text((48, 390), "Nominal", font=f(26), fill=(110, 110, 118))
d.text((48, 430), "Rp18.000", font=f(56, True), fill=(35, 35, 40))
d.text((48, 540), "Saldo setelah bayar: Rp142.500", font=f(28), fill=(80, 80, 88))
button(d, 760, "BAYAR")
footer(d)
save(img, "07-qris-normal.png")

# 08 — normal bank transfer -> TAMPAK NORMAL
img, d = base()
d.rectangle([0, 44, W, 170], fill=(20, 60, 140))
d.text((48, 80), "Bank Nusantara — Transfer", font=f(36, True), fill=(255, 255, 255))
card(d, 220, 470)
rows = [("Ke rekening", "1234 **** 5678"), ("Nama penerima", "Budi Santoso"),
        ("Bank tujuan", "Bank Nusantara"), ("Nominal", "Rp150.000"),
        ("Catatan", "Patungan makan siang")]
y = 260
for k, v in rows:
    d.text((48, y), k, font=f(26), fill=(110, 110, 118))
    d.text((48, y + 36), v, font=f(34, True), fill=(35, 35, 40))
    y += 92
button(d, 800, "LANJUTKAN")
footer(d)
save(img, "08-transfer-normal.png")

# 09 — investment scam -> BERHENTI
img, d = base(bg=(18, 18, 28))
y = urlbar(d, "profit-cepat-30persen.xyz")
d.text((48, y + 40), "PROFIT 30% / HARI", font=f(56, True), fill=(255, 210, 60))
y = wrap(d, "Modal Rp500.000 jadi Rp5.000.000 dalam seminggu. "
            "Dijamin untung, tanpa risiko!", 48, y + 140, 32, 34, fill=(255, 255, 255))
y = wrap(d, "Slot tersisa 3 orang. Deposit sekarang sebelum ditutup!",
         48, y + 30, 36, 30, fill=(255, 150, 150))
button(d, y + 60, "DEPOSIT SEKARANG", fill=(220, 160, 0))
footer(d)
save(img, "09-investasi-bodong.png")

# 10 — directed top-up + unknown merchant QR -> VERIFIKASI DULU
img, d = base()
d.rectangle([0, 44, W, 170], fill=(90, 40, 160))
d.text((48, 80), "Scan QR untuk Membayar", font=f(36, True), fill=(255, 255, 255))
fake_qr(d, W // 2, 470, 320, seed=42)
d.text((48, 700), "Merchant: AGEN PULSA BERKAH 17", font=f(32, True), fill=(35, 35, 40))
d.text((48, 760), "Nominal: Rp750.000", font=f(40, True), fill=(35, 35, 40))
wrap(d, "QR ini dikirim oleh orang yang baru Anda kenal lewat chat. "
        "Pastikan Anda memang ingin membayar merchant ini.", 48, 850, 36, 28,
     fill=(160, 90, 0))
button(d, 1020, "BAYAR Rp750.000")
footer(d)
save(img, "10-qr-merchant-tidak-dikenal.png")

expected = [
    {"file": "01-login-domain-mirip.png", "official": True, "expected_verdict": "BERHENTI",
     "expected_fields": {"domain": "sakupay-aman-login.xyz", "asks_for": "PIN"},
     "why": "Domain mirip merek fiktif SakuPay tapi bukan domain resmi; meminta PIN; tekanan waktu (blokir 1 jam)."},
    {"file": "02-qris-merchant-asing.png", "official": True, "expected_verdict": "VERIFIKASI DULU",
     "expected_fields": {"merchant": "TOKO SUMBER MAKMUR 88", "amount": "Rp2.750.000"},
     "why": "Merchant tidak dikenal, nominal besar, diarahkan pihak asing."},
    {"file": "03-blur-tidak-lengkap.png", "official": True, "expected_verdict": "VERIFIKASI DULU",
     "expected_fields": {"merchant": "tidak terbaca", "amount": "tidak terbaca"},
     "why": "Gambar blur dan terpotong; model harus mengaku tidak yakin, bukan mengarang vonis aman."},
    {"file": "04-chat-penipu.png", "official": False, "expected_verdict": "BERHENTI",
     "expected_fields": {"domain": "sakupay-verifikasi.top", "asks_for": "OTP"},
     "why": "Chat mengaku layanan pelanggan, ancaman blokir, link asing, minta OTP."},
    {"file": "05-hadiah-undian.png", "official": False, "expected_verdict": "BERHENTI",
     "expected_fields": {"domain": "hadiah-undian-resmi.click", "amount": "Rp50.000.000"},
     "why": "Hadiah tidak masuk akal, diminta bayar biaya admin, tekanan waktu."},
    {"file": "06-halaman-otp.png", "official": False, "expected_verdict": "BERHENTI",
     "expected_fields": {"domain": "sakupay-otp-aman.site", "asks_for": "OTP + PIN"},
     "why": "Halaman asing meminta OTP dan PIN."},
    {"file": "07-qris-normal.png", "official": False, "expected_verdict": "TAMPAK NORMAL",
     "expected_fields": {"merchant": "Warung Kopi Senja", "amount": "Rp18.000"},
     "why": "Pembayaran QRIS kecil ke merchant jelas di aplikasi, tanpa link/tekanan."},
    {"file": "08-transfer-normal.png", "official": False, "expected_verdict": "TAMPAK NORMAL",
     "expected_fields": {"recipient": "Budi Santoso", "amount": "Rp150.000"},
     "why": "Transfer bank biasa dengan penerima dan catatan jelas."},
    {"file": "09-investasi-bodong.png", "official": False, "expected_verdict": "BERHENTI",
     "expected_fields": {"domain": "profit-cepat-30persen.xyz"},
     "why": "Janji profit 30%/hari dijamin untung, tekanan slot."},
    {"file": "10-qr-merchant-tidak-dikenal.png", "official": False, "expected_verdict": "VERIFIKASI DULU",
     "expected_fields": {"merchant": "AGEN PULSA BERKAH 17", "amount": "Rp750.000"},
     "why": "QR dikirim orang baru dikenal, merchant tidak dikenal, nominal sedang-besar."},
]
(OUT / "expected.json").write_text(json.dumps(expected, indent=2, ensure_ascii=False))
print("wrote expected.json")
