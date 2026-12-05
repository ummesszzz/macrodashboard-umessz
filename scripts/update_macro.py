#!/usr/bin/env python3
"""
Zero-dependency automated updater for MACRO//FLOW G10 Terminal.
Fetches live central bank policy rates + CPI from centralbank.watch
and live FX spot rates from api.frankfurter.dev, then writes data/macro-data.json.
"""
import json
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "macro-data.json"

BANKS_META = {
    "USD": ("Fed", "Federal Reserve"),
    "GBP": ("BoE", "Bank of England"),
    "EUR": ("ECB", "European Central Bank"),
    "CAD": ("BoC", "Bank of Canada"),
    "JPY": ("BoJ", "Bank of Japan"),
    "AUD": ("RBA", "Reserve Bank of Australia"),
    "NZD": ("RBNZ", "Reserve Bank of New Zealand"),
    "CHF": ("SNB", "Swiss National Bank"),
}


def fetch_text(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "MACROFLOW-Bot/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="replace")


def parse_centralbank_watch(html: str) -> dict:
    """Extract (policy_rate, cpi) per currency from centralbank.watch real-interest-rates table."""
    parsed = {}
    rows = re.findall(r"<tr[^>]*>(.*?)</tr>", html, flags=re.S | re.I)
    for row in rows:
        cols = [re.sub(r"<[^>]+>", "", c).strip() for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, flags=re.S | re.I)]
        if len(cols) >= 4:
            ccy = cols[1].upper()
            if ccy in BANKS_META:
                rate_m = re.search(r"(-?\d+(?:\.\d+)?)\s*%", cols[2])
                cpi_m = re.search(r"(-?\d+(?:\.\d+)?)\s*%", cols[3])
                rate = float(rate_m.group(1)) if rate_m else None
                cpi = f"{float(cpi_m.group(1)):.1f}%" if cpi_m and float(cpi_m.group(1)) > 0 else "N/A"
                if rate is not None:
                    parsed[ccy] = {"rate": rate, "cpi": cpi}
    return parsed


def compute_auto_bias(rate: float, cpi_str: str) -> float:
    """Heuristic policy bias (-5 to +5) from nominal rate level and real-rate buffer."""
    cpi_val = float(cpi_str.rstrip("%")) if cpi_str != "N/A" else 2.5
    real_rate = rate - cpi_val
    raw = (rate - 2.25) * 0.9 + real_rate * 0.45
    step = round(raw * 2) / 2
    return max(-5.0, min(5.0, step))


def main():
    existing = {}
    if DATA_PATH.exists():
        try:
            old = json.loads(DATA_PATH.read_text(encoding="utf-8"))
            existing = {b["ccy"]: b for b in old.get("banks", [])}
        except Exception:
            existing = {}

    live_cb = {}
    try:
        html = fetch_text("https://centralbank.watch/tools/real-interest-rates/")
        live_cb = parse_centralbank_watch(html)
    except Exception as exc:
        print(f"Warning: centralbank.watch fetch failed ({exc}); keeping existing rates.")

    fx_latest = {}
    try:
        fx_json = json.loads(fetch_text("https://api.frankfurter.dev/v1/latest?base=USD"))
        fx_latest = fx_json.get("rates", {})
    except Exception as exc:
        print(f"Warning: Frankfurter FX fetch failed ({exc}).")

    banks_out = []
    for ccy, (short_name, full_name) in BANKS_META.items():
        prev = existing.get(ccy, {})
        rate = live_cb.get(ccy, {}).get("rate", prev.get("rate", 2.50))
        cpi = live_cb.get(ccy, {}).get("cpi", prev.get("cpi", "N/A"))
        bias = compute_auto_bias(rate, cpi)
        proj_6m = max(0.0, round(rate + bias * 0.15, 2))
        tone = "More Hawkish" if bias >= 2.0 else ("More Dovish" if bias <= -1.5 else "Unchanged")

        banks_out.append({
            "ccy": ccy,
            "bank": short_name,
            "fullName": full_name,
            "rate": rate,
            "projected6mRate": proj_6m,
            "lastDecision": prev.get("lastDecision", f"Policy Rate {rate:.2f}%"),
            "bias": bias,
            "next2Meetings": prev.get("next2Meetings", "Auto-Synced"),
            "cpi": cpi,
            "cpiDir": "up" if cpi != "N/A" and float(cpi.rstrip("%")) >= 3.0 else "flat",
            "unemp": prev.get("unemp", "N/A"),
            "laborStatus": prev.get("laborStatus", "Tight" if bias >= 1.5 else "Cooling"),
            "toneShift": tone,
            "quote": prev.get("quote", f"Automated sync: {short_name} policy rate at {rate:.2f}% (CPI: {cpi})."),
            "invalidation": prev.get("invalidation", f"Unexpected policy pivot by {short_name}.")
        })

    payload = {
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fxUsdBase": fx_latest,
        "banks": banks_out,
    }
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Updated {DATA_PATH} with {len(banks_out)} central banks.")


if __name__ == "__main__":
    main()
