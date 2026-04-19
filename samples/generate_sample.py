"""Generate a realistic sample GST invoice PDF for testing."""
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
import os

OUTPUT = os.path.join(os.path.dirname(__file__), "sample_invoice_1.pdf")

styles = getSampleStyleSheet()
title_style = ParagraphStyle("Title2", parent=styles["Title"], fontSize=16, spaceAfter=2*mm)
heading_style = ParagraphStyle("Heading", parent=styles["Normal"], fontSize=10, spaceAfter=1*mm, spaceBefore=3*mm, textColor=colors.black)
normal = styles["Normal"]
small = ParagraphStyle("Small", parent=normal, fontSize=9)

def build():
    doc = SimpleDocTemplate(OUTPUT, pagesize=A4,
                            leftMargin=15*mm, rightMargin=15*mm,
                            topMargin=15*mm, bottomMargin=15*mm)
    elements = []

    # Header
    elements.append(Paragraph("<b>TAX INVOICE</b>", title_style))
    elements.append(Spacer(1, 3*mm))

    # Seller info
    seller_data = [
        [Paragraph("<b>Sold By:</b>", small), Paragraph("Rajesh Electronics Pvt Ltd", small)],
        [Paragraph("<b>GSTIN:</b>", small), Paragraph("29AABCU9603R1ZJ", small)],
        [Paragraph("<b>Address:</b>", small), Paragraph("42, MG Road, Bengaluru, Karnataka - 560001", small)],
    ]
    seller_table = Table(seller_data, colWidths=[30*mm, 130*mm])
    seller_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
        ("TOPPADDING", (0, 0), (-1, -1), 1),
    ]))
    elements.append(seller_table)
    elements.append(Spacer(1, 3*mm))

    # Invoice details
    inv_data = [
        [Paragraph("<b>Invoice No:</b>", small), Paragraph("RE/2024-25/0042", small),
         Paragraph("<b>Invoice Date:</b>", small), Paragraph("15/01/2024", small)],
    ]
    inv_table = Table(inv_data, colWidths=[28*mm, 55*mm, 30*mm, 45*mm])
    inv_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.grey),
        ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.lightgrey),
        ("BACKGROUND", (0, 0), (0, 0), colors.Color(0.95, 0.95, 0.95)),
        ("BACKGROUND", (2, 0), (2, 0), colors.Color(0.95, 0.95, 0.95)),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    elements.append(inv_table)
    elements.append(Spacer(1, 5*mm))

    # Buyer info
    elements.append(Paragraph("<b>Bill To:</b>", heading_style))
    buyer_data = [
        [Paragraph("M/s Kumar Trading Co", small)],
        [Paragraph("GSTIN: 27AAPFU0939F1ZV", small)],
        [Paragraph("15, FC Road, Pune, Maharashtra - 411004", small)],
    ]
    buyer_table = Table(buyer_data, colWidths=[160*mm])
    buyer_table.setStyle(TableStyle([
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
        ("TOPPADDING", (0, 0), (-1, -1), 1),
    ]))
    elements.append(buyer_table)
    elements.append(Spacer(1, 5*mm))

    # Items table
    items_header = ["Sr.", "Description", "HSN", "Qty", "Rate (Rs.)", "Amount (Rs.)"]
    items_data = [
        items_header,
        ["1", "LED Monitor 24 inch", "8528", "5", "12,000.00", "60,000.00"],
        ["2", "Wireless Keyboard", "8471", "10", "1,500.00", "15,000.00"],
        ["3", "USB Mouse", "8471", "10", "500.00", "5,000.00"],
        ["4", "HDMI Cable 2m", "8544", "5", "400.00", "2,000.00"],
    ]
    items_table = Table(items_data, colWidths=[12*mm, 60*mm, 20*mm, 15*mm, 30*mm, 30*mm])
    items_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.Color(0.2, 0.2, 0.6)),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.black),
        ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.grey),
        ("ALIGN", (0, 0), (0, -1), "CENTER"),
        ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    elements.append(items_table)
    elements.append(Spacer(1, 3*mm))

    # Totals
    right_style = ParagraphStyle("Right", parent=small, alignment=TA_RIGHT)
    totals_data = [
        ["", "", "", "", Paragraph("<b>Sub Total</b>", small), "82,000.00"],
        ["", "", "", "", Paragraph("<b>CGST @9%</b>", small), "7,380.00"],
        ["", "", "", "", Paragraph("<b>SGST @9%</b>", small), "7,380.00"],
        ["", "", "", "", Paragraph("<b>Grand Total</b>", small), Paragraph("<b>Rs. 96,760.00</b>", small)],
    ]
    totals_table = Table(totals_data, colWidths=[12*mm, 60*mm, 20*mm, 15*mm, 30*mm, 30*mm])
    totals_table.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (-1, 0), (-1, -1), "RIGHT"),
        ("LINEABOVE", (-2, -1), (-1, -1), 1, colors.black),
        ("LINEBELOW", (-2, -1), (-1, -1), 1, colors.black),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    elements.append(totals_table)
    elements.append(Spacer(1, 5*mm))

    # Amount in words
    elements.append(Paragraph("<b>Amount in Words:</b> Ninety Six Thousand Seven Hundred Sixty Rupees Only", small))
    elements.append(Spacer(1, 10*mm))

    # Footer
    elements.append(Paragraph("This is a computer-generated invoice.", small))

    doc.build(elements)
    print(f"Sample invoice created: {OUTPUT}")


if __name__ == "__main__":
    build()
