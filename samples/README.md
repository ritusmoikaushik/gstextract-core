# Samples

Only the synthetic invoice generator (`generate_sample.py`) is included in this repository.

## Why no real invoices?

The hosted version at [gstextract.com](https://gstextract.com) is tested against real supplier invoices from Amazon, Flipkart, Zomato, Swiggy, BookMyShow, RedBus, Myntra and others. Those invoices contain real GSTINs, amounts, and business identifiers that are not appropriate to redistribute in a public repository (both copyright and privacy reasons).

## Generating a synthetic sample

For a quick test:

```bash
python samples/generate_sample.py
```

This creates a minimal GST invoice PDF with synthetic vendor details that you can feed to the extractor.

## Bringing your own invoices

Any digital GST invoice PDF should work — invoices from Tally, Zoho Books, Busy, Vyapar, or any major e-commerce platform are all suitable. Drop them in a folder and run:

```bash
python main.py path/to/your-folder/ -o results.xlsx
```
