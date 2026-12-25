#!/usr/bin/env python3
"""Cek Dulu — pemeriksa screenshot penipuan lokal (prototipe VisionPsy Hackathon).

VisionPsy2 (GGUF, llama.cpp, CPU) membaca screenshot dan mengekstrak field
terstruktur. Lapisan aturan deterministik yang memutuskan vonis akhir
(fail-closed): model yang ragu / gambar tidak terbaca tidak pernah menghasilkan
"TAMPAK NORMAL".

Penggunaan:
  python3 src/cek_dulu.py dataset/01-login-domain-mirip.png
  python3 src/cek_dulu.py --all-official
  python3 src/cek_dulu.py --backend mock dataset/07-qris-normal.png

Backend:
  llama  (default) VisionPsy2-850M q4_k_m-imat + mmproj q8 via llama-mtmd-cli
  mock   fallback terstruktur tanpa model (hanya untuk uji pipa; vonis selalu
         VERIFIKASI DULU karena tidak ada yang benar-benar membaca gambar)
"""
import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLI = ROOT / "tools/llama.cpp/build/bin/llama-mtmd-cli"
MODEL = ROOT / "models/VisionPsy2-850M-q4_k_m-imat.gguf"
MMPROJ = ROOT / "models/mmproj-VisionPsy2-850M-q8.gguf"

PROMPT = """You are reading a phone screenshot for a scam-check app. Read ALL visible text blocks from top to bottom, including every chat bubble and small print. Read ONLY what is visible. Do not invent text that is blurry or cut off; mark it unreadable. "readable" is "clear" if most text is legible, "partial" if some key fields are blurry/cut, "unreadable" only if almost nothing can be read. "asks_for" must list ONLY things the screen explicitly asks the user to enter or pay; use [] if none. Do not copy the whole option list. Include "pin"/"otp"/"password" ONLY if a visible input field or sentence explicitly asks for that secret; a normal transfer/payment confirmation screen does NOT ask for PIN unless a PIN field is shown. Use JSON null (not the string "null") for missing values. "screen_type": "chat" if it shows messaging chat bubbles, "web" if a browser URL bar is visible, "app" only for a finance-app screen with neither chat bubbles nor URL bar.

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
}"""

SUSPICIOUS_TLDS = (".xyz", ".top", ".site", ".click", ".online", ".icu", ".buzz")


def run_llama(image: Path, threads=4, ctx=8192, max_tokens=384, image_max_tokens=4096):
    cmd = [
        str(CLI), "-m", str(MODEL), "--mmproj", str(MMPROJ),
        "--image", str(image), "-p", PROMPT, "-n", str(max_tokens),
        "--temp", "0", "-t", str(threads), "-c", str(ctx),
        "--image-min-tokens", "64", "--image-max-tokens", str(image_max_tokens),
        "--jinja", "-ngl", "0",
    ]
    t0 = time.time()
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    elapsed = time.time() - t0
    out = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", proc.stdout)
    out = out.split("[end of text]")[0].split("<|im_end|>")[0].strip()
    if proc.returncode != 0:
        raise RuntimeError(f"llama-mtmd-cli exit={proc.returncode}\n{proc.stderr[-2000:]}")
    return out, elapsed, proc.stderr


def parse_json(text):
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        # tolerate trailing commas
        try:
            return json.loads(re.sub(r",\s*([}\]])", r"\1", m.group(0)))
        except json.JSONDecodeError:
            return None


def decide(f):
    """Deterministic fail-closed verdict from extracted fields."""
    reasons = []
    if not f:
        return "VERIFIKASI DULU", ["Model tidak menghasilkan data terstruktur; jangan lanjut sebelum yakin."]
    asks = [str(a).lower() for a in (f.get("asks_for") or [])]
    domain = (f.get("domain") or "").lower()
    if domain in ("null", "none", "unknown"):
        domain = ""
    screen = str(f.get("screen_type") or "unknown").lower()
    amount = f.get("amount_idr")
    try:
        amount = float(amount) if amount is not None else None
    except (TypeError, ValueError):
        amount = None

    if any(a in asks for a in ("otp", "pin", "password")):
        if domain or screen in ("web", "chat"):
            reasons.append("Halaman/chat meminta PIN/OTP/password — pihak resmi tidak pernah meminta itu lewat link/chat.")
            return "BERHENTI", reasons
        reasons.append("Ada permintaan PIN/OTP; pastikan ini aplikasi resmi yang Anda buka sendiri, bukan dari link/chat.")
        return "VERIFIKASI DULU", reasons
    if f.get("prize_or_investment_claim"):
        reasons.append("Ada klaim hadiah/profit tidak masuk akal.")
        return "BERHENTI", reasons
    if domain and domain.endswith(SUSPICIOUS_TLDS):
        reasons.append(f"Domain '{domain}' memakai TLD yang sering dipakai phishing dan bukan domain resmi.")
        return "BERHENTI", reasons
    if f.get("urgency_or_threat") and domain:
        reasons.append("Ada tekanan waktu/ancaman blokir dari halaman berdomain asing.")
        return "BERHENTI", reasons
    if f.get("readable") in ("partial", "unreadable"):
        reasons.append("Gambar tidak terbaca penuh; model tidak boleh mengarang vonis aman.")
        return "VERIFIKASI DULU", reasons
    if amount is not None and amount >= 500_000 and (
            f.get("directed_by_unknown_person") or f.get("merchant_or_recipient")):
        reasons.append(f"Nominal besar (Rp{amount:,.0f}) ke merchant/penerima yang perlu dipastikan dulu.".replace(",", "."))
        return "VERIFIKASI DULU", reasons
    if f.get("directed_by_unknown_person"):
        reasons.append("Anda diarahkan pihak tidak dikenal.")
        return "VERIFIKASI DULU", reasons
    reasons.append("Tidak ditemukan tanda bahaya pada yang terbaca; tetap periksa merchant dan nominal sebelum bayar.")
    return "TAMPAK NORMAL", reasons


def check(image: Path, backend="llama", image_max_tokens=4096):
    if backend == "mock":
        fields = None
        raw, elapsed = "(mock backend: tidak ada model yang membaca gambar)", 0.0
    else:
        raw, elapsed, _stderr = run_llama(image, image_max_tokens=image_max_tokens)
        fields = parse_json(raw)
    verdict, reasons = decide(fields)
    return {
        "image": image.name,
        "backend": backend,
        "elapsed_s": round(elapsed, 1),
        "fields": fields,
        "verdict": verdict,
        "reasons": reasons,
        "raw_model_output": raw,
    }


def main():
    ap = argparse.ArgumentParser(description="Cek Dulu — pemeriksa screenshot penipuan lokal")
    ap.add_argument("images", nargs="*", help="path gambar screenshot")
    ap.add_argument("--backend", choices=["llama", "mock"], default="llama")
    ap.add_argument("--all-official", action="store_true",
                    help="jalankan 3 contoh resmi dari dataset/expected.json")
    ap.add_argument("--out", help="simpan hasil JSON ke file ini")
    ap.add_argument("--image-max-tokens", type=int, default=4096)
    args = ap.parse_args()

    images = [Path(p) for p in args.images]
    expected = {}
    if args.all_official:
        data = json.loads((ROOT / "dataset/expected.json").read_text())
        images = [ROOT / "dataset" / e["file"] for e in data if e["official"]]
        expected = {e["file"]: e["expected_verdict"] for e in data}
    if not images:
        ap.error("beri path gambar atau --all-official")

    results = []
    for img in images:
        r = check(img, args.backend, args.image_max_tokens)
        if img.name in expected:
            r["expected_verdict"] = expected[img.name]
            r["match"] = r["verdict"] == expected[img.name]
        results.append(r)
        print(f"\n=== {r['image']} ({r['elapsed_s']}s) ===")
        print(f"VONIS: {r['verdict']}" + (f"  (harapan: {r['expected_verdict']}, "
              f"{'COCOK' if r['match'] else 'TIDAK COCOK'})" if "expected_verdict" in r else ""))
        for reason in r["reasons"]:
            print(f"  - {reason}")
        print("Field terbaca:", json.dumps(r["fields"], ensure_ascii=False))
    if args.out:
        Path(args.out).write_text(json.dumps(results, indent=2, ensure_ascii=False))
        print(f"\nHasil disimpan ke {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
