# airandseabox-freight-calc

Command-line port of the freight calculator on the **Rates page of Air & Sea Box
(IBC / Seabox International Inc.)**: <https://airandseabox.com/rates/>.

**Source:** every rate, fee, formula and the customs duty/VAT table in this repo
comes from that page, which describes its tariff data as the "IBC-SEABOX
duty/vat sheet". Nothing here is independently sourced, and this project is not
affiliated with or endorsed by the company.

The site's calculator runs entirely in the browser. `freight.py` is a single
self-contained file that reproduces its formulas and embeds its customs tariff
table (594 categories), both taken from the page as of 2026-12-31. Output
matched the live page to the cent on the cases tested. If the site changes its
rates, update the constants at the top of `freight.py` and the `TARIFF` table
at the bottom.

Needs Python 3.8+, no dependencies.

## Usage

```
python freight.py <air|sea> <category> <item value USD> <weight lb>
```

```
python freight.py air "air fryer" 120 14.5
python freight.py sea toys 40 12
python freight.py --list fryer        # search categories
python freight.py air toys 40 2 --json
```

The category can be a full name or any unique part of it (case-insensitive).

Options: `--json`, `--duty PCT`, `--vat PCT`, `--rate TTD_PER_USD`.

## Rates

| | Airbox | Seabox |
|---|---|---|
| Freight (USD) | $4.00 first lb, $3.00 per extra lb | $2.85 per lb |
| Fuel surcharge | 25% of freight | none |
| Handling fee (TTD) | 16.00 | 30.00 |
| Box Protection (TTD) | 14.40 | 14.96 |
| Online purchase tax | 7% of item value | none |
| Weight limit | none | 200 lb |

- Exchange rate: 7.2 TTD per USD.
- Customs value = item value + freight (fuel and local fees excluded).
- Duty = customs value x duty rate.
- Online purchase tax is waived when duty and VAT are both 0%.
- VAT = (customs value + duty + online purchase tax) x VAT rate.

This is an unofficial estimate tool, not a quote.
