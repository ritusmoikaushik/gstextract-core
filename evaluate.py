"""Batch evaluation script for GSTExtract accuracy benchmarking.

Usage:
    python evaluate.py <invoice_folder> [--ground-truth <gt_folder>] [--output <report.csv>]
"""

import argparse
import csv
import json
import logging
import math
import os
import sys
from collections import defaultdict

from ocr.ocr_engine import extract_text
from utils.text_cleaner import clean_text
from parser.gst_extractor import extract_all

SUPPORTED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}

FIELDS = [
    "vendor_name", "gstin", "invoice_number", "invoice_date",
    "total_amount", "cgst", "sgst", "igst",
]
STRING_FIELDS = {"vendor_name", "gstin", "invoice_number", "invoice_date"}
AMOUNT_FIELDS = {"total_amount", "cgst", "sgst", "igst"}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stderr,
)
logger = logging.getLogger(__name__)


def find_invoices(folder):
    """Return sorted list of supported invoice files in folder."""
    files = []
    for name in sorted(os.listdir(folder)):
        ext = os.path.splitext(name)[1].lower()
        if ext in SUPPORTED_EXTENSIONS:
            files.append(os.path.join(folder, name))
    return files


def run_pipeline(file_path):
    """Run OCR + clean + extract on a single file. Returns result dict or None on error."""
    raw_text = extract_text(file_path)
    if not raw_text or not raw_text.strip():
        return {f: ("" if f in STRING_FIELDS else 0.0) for f in FIELDS}
    cleaned = clean_text(raw_text)
    result = extract_all(cleaned)
    return result


def load_ground_truth(gt_folder, invoice_filename):
    """Load ground truth JSON for an invoice file. Returns dict or None."""
    base = os.path.splitext(invoice_filename)[0]
    gt_path = os.path.join(gt_folder, base + ".json")
    if not os.path.isfile(gt_path):
        return None
    with open(gt_path, "r", encoding="utf-8") as f:
        return json.load(f)


def fields_match(field, extracted, expected):
    """Compare extracted vs expected value for a single field."""
    if field in STRING_FIELDS:
        return str(extracted).strip().lower() == str(expected).strip().lower()
    else:
        try:
            return math.isclose(float(extracted), float(expected), abs_tol=0.01)
        except (ValueError, TypeError):
            return False


def write_report(results, gt_results, output_path):
    """Write CSV report. gt_results may be empty if no ground truth."""
    has_gt = any(gt is not None for gt in gt_results)

    headers = ["file_name"] + FIELDS + ["confidence_score"]
    if has_gt:
        for f in FIELDS:
            headers.append(f"gt_{f}")
        for f in FIELDS:
            headers.append(f"match_{f}")

    with open(output_path, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=headers)
        writer.writeheader()

        for (fname, result), gt in zip(results, gt_results):
            row = {"file_name": fname}
            for f in FIELDS:
                row[f] = result.get(f, "")
            row["confidence_score"] = result.get("confidence_score", 0)

            if has_gt and gt is not None:
                for f in FIELDS:
                    row[f"gt_{f}"] = gt.get(f, "")
                    row[f"match_{f}"] = "Y" if fields_match(f, result.get(f, ""), gt.get(f, "")) else "N"
            elif has_gt:
                for f in FIELDS:
                    row[f"gt_{f}"] = ""
                    row[f"match_{f}"] = ""

            writer.writerow(row)


def print_accuracy_metrics(results, gt_results):
    """Print field-level and overall accuracy metrics to stderr."""
    gt_count = 0
    field_correct = defaultdict(int)
    field_failures = defaultdict(list)  # field -> [(file, extracted, expected)]
    all_correct_count = 0

    for (fname, result), gt in zip(results, gt_results):
        if gt is None:
            continue
        gt_count += 1
        all_match = True

        for f in FIELDS:
            extracted = result.get(f, "")
            expected = gt.get(f, "")
            if fields_match(f, extracted, expected):
                field_correct[f] += 1
            else:
                all_match = False
                field_failures[f].append((fname, extracted, expected))

        if all_match:
            all_correct_count += 1

    if gt_count == 0:
        return

    print("\n" + "=" * 60, file=sys.stderr)
    print("ACCURACY REPORT", file=sys.stderr)
    print("=" * 60, file=sys.stderr)
    print(f"Invoices with ground truth: {gt_count}", file=sys.stderr)
    print(f"Overall invoice accuracy: {all_correct_count}/{gt_count} "
          f"({100 * all_correct_count / gt_count:.1f}%)", file=sys.stderr)
    print(file=sys.stderr)

    print("Field-level accuracy:", file=sys.stderr)
    for f in FIELDS:
        correct = field_correct[f]
        pct = 100 * correct / gt_count
        print(f"  {f:20s}: {correct}/{gt_count} ({pct:.1f}%)", file=sys.stderr)
    print(file=sys.stderr)

    # Core Business Accuracy (GSTIN + invoice_number + total_amount all correct)
    core_fields = {"gstin", "invoice_number", "total_amount"}
    core_correct = 0
    for (fname, result), gt in zip(results, gt_results):
        if gt is None:
            continue
        all_core_ok = True
        for f in core_fields:
            if not fields_match(f, result.get(f, ""), gt.get(f, "")):
                all_core_ok = False
                break
        if all_core_ok:
            core_correct += 1
    core_pct = 100 * core_correct / gt_count
    print(f"Core Business Accuracy (GSTIN+InvNo+Total): {core_correct}/{gt_count} "
          f"({core_pct:.1f}%)", file=sys.stderr)
    print(file=sys.stderr)

    # Failure details
    if field_failures:
        print("Failure details:", file=sys.stderr)
        # Sort fields by failure count (most failures first)
        for f in sorted(field_failures, key=lambda x: len(field_failures[x]), reverse=True):
            failures = field_failures[f]
            print(f"\n  {f} ({len(failures)} failures):", file=sys.stderr)
            for fname, extracted, expected in failures:
                print(f"    {fname}: extracted={extracted!r}, expected={expected!r}",
                      file=sys.stderr)

    print("=" * 60, file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(
        description="GSTExtract — Batch evaluation and accuracy benchmarking"
    )
    parser.add_argument("invoice_folder", help="Folder containing invoice files")
    parser.add_argument("--ground-truth", dest="gt_folder", default=None,
                        help="Folder containing ground truth JSON files")
    parser.add_argument("--output", default="evaluation_report.csv",
                        help="Output CSV report path (default: evaluation_report.csv)")
    args = parser.parse_args()

    invoice_folder = os.path.abspath(args.invoice_folder)
    if not os.path.isdir(invoice_folder):
        print(f"Error: Invoice folder not found: {invoice_folder}", file=sys.stderr)
        sys.exit(1)

    gt_folder = None
    if args.gt_folder:
        gt_folder = os.path.abspath(args.gt_folder)
        if not os.path.isdir(gt_folder):
            print(f"Error: Ground truth folder not found: {gt_folder}", file=sys.stderr)
            sys.exit(1)

    invoices = find_invoices(invoice_folder)
    if not invoices:
        print(f"Error: No supported files found in {invoice_folder}", file=sys.stderr)
        sys.exit(1)

    logger.info("Found %d invoice(s) to process", len(invoices))

    results = []      # [(filename, result_dict)]
    gt_results = []   # [gt_dict or None]

    for file_path in invoices:
        fname = os.path.basename(file_path)
        logger.info("Processing: %s", fname)

        try:
            result = run_pipeline(file_path)
        except Exception as e:
            logger.error("Failed to process %s: %s", fname, e)
            result = {f: ("" if f in STRING_FIELDS else 0.0) for f in FIELDS}
            result["confidence_score"] = 0

        results.append((fname, result))

        gt = None
        if gt_folder:
            gt = load_ground_truth(gt_folder, fname)
            if gt is None:
                logger.warning("No ground truth found for %s", fname)
        gt_results.append(gt)

    # Write CSV report
    output_path = os.path.abspath(args.output)
    write_report(results, gt_results, output_path)
    logger.info("Report written to: %s", output_path)

    # Print accuracy metrics if ground truth was provided
    if gt_folder:
        print_accuracy_metrics(results, gt_results)

    sys.exit(0)


if __name__ == "__main__":
    main()
