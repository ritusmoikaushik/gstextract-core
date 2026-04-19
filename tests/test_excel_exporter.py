import sys
import os
import tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from openpyxl import load_workbook
from exporter.excel_exporter import export_to_excel, HEADERS


SAMPLE_DATA = {
    "vendor_name": "ACME TRADING CO",
    "gstin": "29AABCU9603R1ZM",
    "invoice_number": "INV/2024/001",
    "invoice_date": "2024-01-15",
    "total_amount": 2360.00,
    "cgst": 180.00,
    "sgst": 180.00,
    "igst": 0.0,
    "confidence_score": 100,
}


class TestExcelExport:
    def test_creates_file(self):
        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
            path = f.name
        try:
            result = export_to_excel(SAMPLE_DATA, path)
            assert result is True
            assert os.path.exists(path)
        finally:
            os.unlink(path)

    def test_headers_are_correct(self):
        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
            path = f.name
        try:
            export_to_excel(SAMPLE_DATA, path)
            wb = load_workbook(path)
            ws = wb.active
            headers = [ws.cell(row=1, column=i).value for i in range(1, 9)]
            assert headers == HEADERS
        finally:
            os.unlink(path)

    def test_headers_are_bold(self):
        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
            path = f.name
        try:
            export_to_excel(SAMPLE_DATA, path)
            wb = load_workbook(path)
            ws = wb.active
            for col in range(1, 9):
                assert ws.cell(row=1, column=col).font.bold is True
        finally:
            os.unlink(path)

    def test_data_row_values(self):
        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
            path = f.name
        try:
            export_to_excel(SAMPLE_DATA, path)
            wb = load_workbook(path)
            ws = wb.active
            assert ws.cell(row=2, column=1).value == "ACME TRADING CO"
            assert ws.cell(row=2, column=2).value == "29AABCU9603R1ZM"
            assert ws.cell(row=2, column=3).value == "INV/2024/001"
            assert ws.cell(row=2, column=4).value == "2024-01-15"
            assert ws.cell(row=2, column=5).value == 2360.00
            assert ws.cell(row=2, column=6).value == 180.00
            assert ws.cell(row=2, column=7).value == 180.00
            assert ws.cell(row=2, column=8).value == 0.0
        finally:
            os.unlink(path)

    def test_one_data_row_only(self):
        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
            path = f.name
        try:
            export_to_excel(SAMPLE_DATA, path)
            wb = load_workbook(path)
            ws = wb.active
            assert ws.max_row == 2
        finally:
            os.unlink(path)

    def test_overwrites_existing(self):
        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
            path = f.name
        try:
            export_to_excel(SAMPLE_DATA, path)
            # Export again with different data
            data2 = {**SAMPLE_DATA, "vendor_name": "NEW VENDOR"}
            export_to_excel(data2, path)
            wb = load_workbook(path)
            ws = wb.active
            assert ws.cell(row=2, column=1).value == "NEW VENDOR"
            assert ws.max_row == 2  # still only 1 data row
        finally:
            os.unlink(path)

    def test_amounts_are_numeric(self):
        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
            path = f.name
        try:
            export_to_excel(SAMPLE_DATA, path)
            wb = load_workbook(path)
            ws = wb.active
            for col in (5, 6, 7, 8):  # Total, CGST, SGST, IGST
                val = ws.cell(row=2, column=col).value
                assert isinstance(val, (int, float))
        finally:
            os.unlink(path)
