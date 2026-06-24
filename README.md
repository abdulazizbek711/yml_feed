# YML Feed Task — Python/Django

Fix and harden the `build_yml()` function that generates a product **YML feed
for Yandex Direct**. The original implementation built XML by raw string
concatenation and contained several bugs (wrong product filtering, broken
prices/availability, duplicated categories, unvalidated old price, unescaped
special characters).

This solution rewrites `build_yml()` on top of `xml.etree.ElementTree`, adds an
automated test suite, and shows how to wire the function into a Django view.

## Project structure

```
yml_feed_task/
├── feed_task.py        # CATEGORIES + PRODUCTS (untouched) + build_yml() + helpers
├── test_feed_task.py   # 16 automated tests (stdlib unittest)
├── django_example.py   # example Django view + caching note
├── requirements.txt    # pinned dependency versions
└── README.md
```

> The core task uses **only the Python standard library**. Django is required
> solely for the example view (`django_example.py`).

## Requirements

- Python 3.11+ (developed and tested on 3.11.6)

## Setup

Create and activate a virtual environment, then install dependencies:

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Windows (Git Bash) / Linux / macOS:**
```bash
python -m venv venv
source venv/Scripts/activate   # on Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
```

## Running

**Generate and print the feed:**
```bash
python feed_task.py
```

**Run the test suite:**
```bash
python -m unittest -v
```

**Check the Django example imports cleanly:**
```bash
python -c "import django_example; print('OK')"
```

## How `build_yml()` works

Pipeline inside the function:

1. Build lookup maps for categories (`id → category`) and the set of active
   category ids.
2. **Filter** products against all inclusion rules via `_is_valid_product()`.
3. **Sort** the surviving offers by `id`.
4. Derive the **categories actually used** by included products — in source
   order, deduplicated.
5. Assemble the tree (`yml_catalog → shop → name/company/url/currencies/
   categories/offers`) with `ET.SubElement`, which **escapes text
   automatically**.
6. Serialize with `ET.tostring(..., encoding="unicode")` and prepend a
   `<?xml version="1.0"?>` declaration.

### Requirement coverage

| # | Requirement | Implementation |
|---|-------------|----------------|
| 1 | Valid parseable XML string | `ElementTree`; declaration without `encoding=` so `ET.fromstring(str)` accepts it |
| 2 | Date `YYYY-MM-DD hh:mm` | `generated_at.strftime("%Y-%m-%d %H:%M")` |
| 3 | Inclusion rules (active, active category, name, price > 0, http(s) image) | `_is_valid_product()` |
| 4 | Categories: used-only, deduped, order 1,2 | derived from included products in source order |
| 5 | Offers sorted by id | `included.sort(key=lambda p: p["id"])` |
| 6 | `available` = `"true"`/`"false"` | `"true" if stock > 0 else "false"` |
| 7 | Price > 0, dot separator, 2 decimals | `Decimal(...).quantize(Decimal("0.01"))` |
| 8 | `<oldprice>` only if given, > 0, strictly greater | `Decimal` comparison |
| 9 | Offer structure | `_append_offer()` builds children in order |
| 10 | Safe special characters | `ET.SubElement().text` auto-escapes `& < > "` |
| 11 | Omit empty `<description>` | added only when non-empty |
| 12 | No silent `except: pass` | explicit predicate filtering |
| 13 | Constraints respected | source data untouched, no hand-written/static XML, no id-based selection |

### Expected result

Included offers: **101, 102, 107** (103–106 are filtered out).
Categories: **1 — Чай**, **2 — Посуда**.

## Design notes

- **Why ElementTree, not string building.** The original code concatenated
  strings, which is exactly what corrupts XML when a product name contains
  `& < > "`. Building the tree and setting `.text` escapes those characters
  automatically, so the document is always well-formed.

- **The XML declaration gotcha.** Returning a `str` that starts with
  `<?xml ... encoding="UTF-8"?>` makes `ET.fromstring(result)` raise
  `ValueError: Unicode strings with encoding declaration are not supported`.
  The declaration is therefore emitted without an `encoding` attribute, and the
  byte encoding (UTF-8) is pinned at the HTTP-response layer where it belongs.

- **`oldprice` as a discount.** It is rendered only when strictly greater than
  the current price; a lower or missing old price is simply omitted rather than
  shown as a fake markup.

- **Filtering over exception-swallowing.** Invalid products are removed by an
  explicit predicate (`_is_valid_product`), so one bad record never aborts the
  feed and nothing is hidden behind a bare `except`.

- **Windows console.** The `__main__` demo writes UTF-8 bytes directly so
  Cyrillic output survives consoles whose codepage isn't UTF-8.
