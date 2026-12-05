"""Download the OSAP long-short return panel used by r76 screening/backtest.

Source: HuggingFace dataset OpenSourceAP/CrossSection, 2026.10 release.
File: Portfolios/Full Sets OP/PredictorLSretWide.parquet (free, no key).
Saves to _work/PredictorLSretWide.parquet (data file, NOT committed to the repo).
Also fetches SignalDoc.csv (signal definitions) next to it.
"""
import os, urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "_work")
os.makedirs(OUT, exist_ok=True)
HF = "https://huggingface.co/datasets/OpenSourceAP/CrossSection/resolve/main"
FILES = {
    "PredictorLSretWide.parquet": f"{HF}/Portfolios/Full%20Sets%20OP/PredictorLSretWide.parquet",
    "SignalDoc.csv": f"{HF}/SignalDoc.csv",
}
HDR = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"}
for name, url in FILES.items():
    dest = os.path.join(OUT, name)
    req = urllib.request.Request(url, headers=HDR)
    with urllib.request.urlopen(req, timeout=120) as resp, open(dest, "wb") as f:
        f.write(resp.read())
    print(f"{name}: {os.path.getsize(dest):,} bytes -> {dest}")
print("OK")
