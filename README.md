# GSTExtract Core

> Open-source Python library for extracting structured data from Indian GST invoice PDFs.

This is the **open-source core** of [GSTExtract](https://gstextract.com) — a tool that reads GST invoice PDFs and exports the fields (GSTIN, invoice number, date, amounts, taxes) to Excel or JSON. It is designed for Indian GST compliance workflows, where every small business has to copy data from supplier PDFs into accounting software at month-end.

## What this library does

Given a GST invoice PDF (digital, not scanned) or an image of one, this library extracts:

- Vendor name
- Supplier GSTIN (with Luhn mod-36 checksum validation)
- Invoice number
- Invoice date
- Total amount
- CGST, SGST, IGST (mutually exclusive per invoice)
- Per-field confidence level (high / medium / low / missing)

Output is structured JSON, optionally exported to a formatted Excel sheet.

## Hosted version

The production site at [gstextract.com](https://gstextract.com) runs a continuously improved version of this engine with additional features:

- Multi-vendor extraction accuracy tuning (Amazon, Flipkart, Zomato, Swiggy, BookMyShow, RedBus, Myntra and others)
- Table-based tax extraction for borderless PDFs
- Multi-invoice detection and splitting for combined PDFs
- Per-field confidence scoring refinements
- Batch upload (up to 20 PDFs) with consolidated Excel output
- Proprietorship invoice edge cases (bare "FROM" blocks, short serials, handwritten variants)
- Browser-based UI with no signup

**This open-source repository is the engine as it stood on 2 March 2026 (Phase 12 production hardening).** Since then, the hosted version has added the capabilities listed above. Fresh releases of this library will be cut periodically and published here.

If you are extracting GST invoices at scale in production, try the hosted tool first — it will give you better accuracy out of the box. Use this library if you want to self-host, customise, or integrate the extraction engine into your own pipeline.

## Installation

```bash
git clone https://github.com/ritusmoikaushik/gstextract-core.git
cd gstextract-core
pip install -r requirements.txt
```

### External dependencies (only needed for scanned PDFs / images)

The library reads digital PDFs natively via `pdfplumber`. For scanned PDFs or images, it falls back to OCR, which requires two system-level tools:

- **Tesseract OCR** — [install guide](https://github.com/tesseract-ocr/tesseract)
- **Poppler** (for `pdf2image`) — [install guide](https://github.com/Belval/pdf2image#first-you-need-poppler)

If your invoices are all digital PDFs from billing software (Tally, Zoho, Busy, or any major vendor's online portal), you do not need Tesseract or Poppler.

## Usage

### Command-line interface

```bash
# Extract from a single invoice
python main.py path/to/invoice.pdf

# Extract with per-field confidence details
python main.py path/to/invoice.pdf --verbose

# Batch process a folder of invoices → consolidated Excel
python main.py path/to/folder/ -o results.xlsx

# Multi-invoice PDF (auto-splits and extracts each segment)
python main.py path/to/combined.pdf --multi
```

Exit codes:
- `0` — extraction succeeded (full or partial)
- `1` — invalid input (bad path or format)
- `2` — system error (e.g., Tesseract not installed when OCR is needed)

### Python library

```python
from ocr.ocr_engine import extract_text
from utils.text_cleaner import clean_text
from parser.gst_extractor import extract_all

# Read invoice text (handles digital PDFs + OCR fallback)
raw_text = extract_text("path/to/invoice.pdf")

# Normalise text
cleaned = clean_text(raw_text)

# Extract all fields with confidence scoring
result = extract_all(cleaned)

print(result)
# {
#   "vendor_name": "ABC Traders Pvt Ltd",
#   "gstin": "27AABCT1234F1Z5",
#   "invoice_number": "INV-2026-00142",
#   "invoice_date": "2026-04-09",
#   "total_amount": 29500.0,
#   "cgst": 2250.0,
#   "sgst": 2250.0,
#   "igst": 0.0,
#   "confidence_score": 95,
#   "needs_review": false
# }
```

### Excel export

```python
from exporter.excel_exporter import export_to_excel

export_to_excel([result], "invoice_data.xlsx")
```

### GSTIN validation

```python
from validator.gstin_validator import validate_gstin

validate_gstin("27AABCT1234F1Z5")
# {
#   "is_valid": True,
#   "state_code": "27",
#   "state_name": "Maharashtra",
#   "pan": "AABCT1234F",
#   "entity_number": "1",
#   "checksum_valid": True
# }
```

## Running tests

```bash
python -m pytest tests/ -v
```

## How the extraction works

The pipeline is deterministic (no ML model), built on regex + keyword anchoring + scoring. This means it is predictable, debuggable, and fast.

```
File loader → Text acquisition → Text normalisation → Zone segmentation
    → Field extraction → Validation → Confidence scoring → Excel export
```

- **Text acquisition**: digital PDFs via `pdfplumber` with `layout=True`. Falls back to Tesseract OCR at 300 DPI for scanned inputs.
- **Zone segmentation**: invoice is split into header (top half) and footer (bottom half). Header fields: GSTIN, vendor name, invoice number, date. Footer fields: total, taxes.
- **GSTIN extraction**: 5-strategy candidate finder (strict regex, relaxed regex, keyword proximity, GST- prefix, broad pattern) plus position-aware OCR correction and seller/buyer scoring.
- **Validation**: GSTIN uses Luhn mod-36 checksum. A structural fallback accepts near-miss GSTINs when confidence is otherwise high.
- **Confidence scoring**: each field is rated high / medium / low / missing based on extraction metadata. The `needs_review` flag is true if any critical field (GSTIN, invoice number, total) is low or missing.

## What is not included

This repository ships the extraction engine only. What is not in this release:

- Web UI (the FastAPI app at gstextract.com is kept private)
- Real sample invoices (see `samples/` — only the synthetic generator is included)
- Ground-truth test data against real vendor invoices (used internally for accuracy benchmarking)
- Multi-vendor accuracy refinements published after 2 March 2026

For a synthetic sample invoice to test the extraction on, run `python samples/generate_sample.py` to generate a minimal GST invoice PDF.

## Contributing

Pull requests welcome for bug fixes, OCR edge cases, new regex patterns for unusual invoice formats, and test coverage improvements.

Note: the hosted version at gstextract.com runs ahead of this repository. Refinements specific to the commercial product may not be merged back here on a tight schedule, but genuinely useful improvements to the core extraction logic will be incorporated over time.

## License

MIT. See [LICENSE](./LICENSE).

## Author

Built by Ritusmoi Kaushik. Hosted product lives at [gstextract.com](https://gstextract.com).

If you find this useful, the site [gstextract.com](https://gstextract.com) is the easiest way to say thanks — try it on a real batch from your folder.
