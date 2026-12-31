#!/usr/bin/env python3
"""Command-line port of the freight calculator at https://airandseabox.com/rates/

Mirrors the page's inline JavaScript (as fetched 2026-12-31). All constants
below come from that script; tariff.json is its CUSTOMS_TARIFF table.

Examples:
  python freight.py air laptops 900 5
  python freight.py sea "AIR FRYER" 120 14.5
  python freight.py --list fryer
  python freight.py air toys 40 2 --json
"""
import argparse
import json
import sys
from pathlib import Path

EXCHANGE_RATE = 7.2      # TTD per 1 USD
OPT_RATE = 0.07          # Online Purchase Tax on item value, Airbox only
INSURANCE_RATE = 0.0     # % of item value (site has it at 0)
DEFAULT_VAT = 12.5       # used when a category has no VAT entry

AIR_FIRST_LB = 4.0       # USD, first lb (also the minimum)
AIR_ADDITIONAL_LB = 3.0  # USD per additional lb, pro-rated
AIR_FUEL_RATE = 0.25     # fuel surcharge on air freight
AIR_HANDLING_TTD = 16.0
AIR_BOX_TTD = 14.4

SEA_PER_LB = 2.85        # USD per lb
SEA_HANDLING_TTD = 30.0
SEA_BOX_TTD = 14.96
SEA_MAX_LBS = 200        # site refuses to quote above this

TARIFF_FILE = Path(__file__).with_name("tariff.json")


def load_tariff():
    with open(TARIFF_FILE, encoding="utf-8") as f:
        return json.load(f)


def find_category(tariff, query):
    """Exact (case-insensitive) match first, then a unique substring match."""
    q = query.strip().lower()
    exact = [k for k in tariff if k.lower() == q]
    if exact:
        return exact[0]
    partial = sorted(k for k in tariff if q in k.lower())
    if len(partial) == 1:
        return partial[0]
    if not partial:
        sys.exit(f'No category matches "{query}". Try: freight.py --list <word>')
    lines = "\n  ".join(partial[:25])
    more = f"\n  ... and {len(partial) - 25} more" if len(partial) > 25 else ""
    sys.exit(f'"{query}" matches {len(partial)} categories, be more specific:\n  {lines}{more}')


def calculate(method, value_usd, weight_lbs, duty_pct, vat_pct, rate=EXCHANGE_RATE):
    """Returns a dict of charges in TTD plus totals. Same order of operations as the site."""
    if method == "air":
        freight_usd = AIR_FIRST_LB if weight_lbs <= 1 else AIR_FIRST_LB + (weight_lbs - 1) * AIR_ADDITIONAL_LB
        fuel_usd = freight_usd * AIR_FUEL_RATE
        handling, box = AIR_HANDLING_TTD, AIR_BOX_TTD
    else:
        freight_usd = SEA_PER_LB * weight_lbs
        fuel_usd = 0.0
        handling, box = SEA_HANDLING_TTD, SEA_BOX_TTD

    duty_rate, vat_rate = duty_pct / 100, vat_pct / 100

    # Customs value (CIF): item + insurance + freight; fuel and local fees excluded
    cif = (value_usd + value_usd * INSURANCE_RATE + freight_usd) * rate
    duty = cif * duty_rate
    # OPT: air only, and waived when both duty and VAT are 0%
    opt = value_usd * rate * OPT_RATE if method == "air" and (duty_rate > 0 or vat_rate > 0) else 0.0
    vat = (cif + duty + opt) * vat_rate

    ttd = {
        "Freight Charges": freight_usd * rate,
        "Fuel surcharge": fuel_usd * rate,
        "Online purchase tax": opt,
        "Duty": duty,
        "Handling fee": handling,
        "Box Protection": box,
        "VAT": vat,
    }
    total = sum(ttd.values())
    return {"charges_ttd": ttd, "total_ttd": total, "total_usd": total / rate, "customs_value_ttd": cif}


def main():
    p = argparse.ArgumentParser(description="Air & Sea Box freight calculator (CLI port of airandseabox.com/rates)")
    p.add_argument("method", nargs="?", choices=["air", "sea"], help="air = Airbox, sea = Seabox")
    p.add_argument("category", nargs="?", help="customs category (name or unique part of it)")
    p.add_argument("value", nargs="?", type=float, help="item value in USD")
    p.add_argument("weight", nargs="?", type=float, help="weight in lb")
    p.add_argument("--list", metavar="WORD", nargs="?", const="", help="list categories, optionally filtered")
    p.add_argument("--duty", type=float, help="override duty %% (skips the category lookup if --vat is also given)")
    p.add_argument("--vat", type=float, help="override VAT %%")
    p.add_argument("--rate", type=float, default=EXCHANGE_RATE, help=f"TTD per USD (default {EXCHANGE_RATE})")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    a = p.parse_args()

    tariff = load_tariff()

    if a.list is not None:
        w = a.list.lower()
        for k in sorted(tariff):
            if w in k.lower():
                c = tariff[k]
                note = f"  [{c['note']}]" if c.get("note") else ""
                print(f"{k}  (Duty {c.get('duty', 0)}%, VAT {c.get('vat', DEFAULT_VAT)}%){note}")
        return

    if None in (a.method, a.category, a.value, a.weight):
        p.error("need: method category value weight   (or --list)")
    if a.value <= 0 or a.weight <= 0:
        p.error("value and weight must be greater than 0")
    if a.method == "sea" and a.weight > SEA_MAX_LBS:
        sys.exit(f"Seabox over {SEA_MAX_LBS} lb needs a custom quote from the company; the site does not calculate it.")

    name = find_category(tariff, a.category)
    cfg = tariff[name]
    duty = a.duty if a.duty is not None else cfg.get("duty", 0)
    vat = a.vat if a.vat is not None else cfg.get("vat", DEFAULT_VAT)

    r = calculate(a.method, a.value, a.weight, duty, vat, a.rate)

    if a.json:
        print(json.dumps({"method": a.method, "category": name, "value_usd": a.value, "weight_lbs": a.weight,
                          "duty_pct": duty, "vat_pct": vat, "exchange_rate": a.rate,
                          **{k: (round(v, 2) if isinstance(v, float) else {n: round(x, 2) for n, x in v.items()})
                             for k, v in r.items()}}, indent=2))
        return

    print(f"{'Airbox' if a.method == 'air' else 'Seabox'} | {name} | Duty {duty}% VAT {vat}%")
    print(f"Item ${a.value:.2f} USD, {a.weight:.2f} lb, {a.rate} TTD/USD")
    if cfg.get("note"):
        print(f"Note: {cfg['note']}")
    print(f"\n{'Charge':<22}{'USD':>12}{'TTD':>12}")
    print("-" * 46)
    for label, t in r["charges_ttd"].items():
        print(f"{label:<22}{t / a.rate:>12.2f}{t:>12.2f}")
    print("-" * 46)
    print(f"{'TOTAL':<22}{r['total_usd']:>12.2f}{r['total_ttd']:>12.2f}")


if __name__ == "__main__":
    main()
