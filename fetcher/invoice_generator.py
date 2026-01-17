"""Simple invoice PDF generator for shipping quotes"""
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from datetime import datetime
import os


def generate_invoice_pdf(
    output_path: str,
    invoice_number: str = None,
    customer_name: str = "Valued Customer",
    phone_number: str = "",
    origin: str = "Origin Port",
    destination: str = "Destination Port",
    container_type: str = "20' Container",
    rate: float = 1500.00,
    additional_notes: str = ""
):
    """Generate a shipping invoice PDF"""
    
    # Create directory if it doesn't exist
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # Generate invoice number if not provided
    if not invoice_number:
        invoice_number = f"INV-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    
    # Create PDF
    doc = SimpleDocTemplate(output_path, pagesize=letter)
    elements = []
    styles = getSampleStyleSheet()
    
    # Title
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#2c3e50'),
        spaceAfter=30,
        alignment=TA_CENTER
    )
    
    title = Paragraph("SHIPPING INVOICE", title_style)
    elements.append(title)
    elements.append(Spacer(1, 0.3*inch))
    
    # Company info
    company_style = ParagraphStyle(
        'Company',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#7f8c8d')
    )
    
    company_info = Paragraph(
        "<b>BullShip Logistics</b><br/>"
        "Email: info@bullship.example<br/>"
        f"Invoice Date: {datetime.now().strftime('%B %d, %Y')}<br/>"
        f"Invoice #: {invoice_number}",
        company_style
    )
    elements.append(company_info)
    elements.append(Spacer(1, 0.5*inch))
    
    # Customer info
    customer_data = [
        ['BILL TO:', ''],
        ['Customer Name:', customer_name],
        ['Phone:', phone_number or 'N/A'],
        ['', ''],
    ]
    
    customer_table = Table(customer_data, colWidths=[2*inch, 4*inch])
    customer_table.setStyle(TableStyle([
        ('FONT', (0, 0), (0, 0), 'Helvetica-Bold', 12),
        ('FONT', (0, 1), (0, -1), 'Helvetica-Bold', 10),
        ('FONT', (1, 0), (-1, -1), 'Helvetica', 10),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#2c3e50')),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    
    elements.append(customer_table)
    elements.append(Spacer(1, 0.5*inch))
    
    # Shipment details
    shipment_data = [
        ['Description', 'Details', 'Amount'],
        ['Origin Port', origin, ''],
        ['Destination Port', destination, ''],
        ['Container Type', container_type, ''],
        ['', '', ''],
        ['Shipping Rate', '', f'${rate:,.2f}'],
        ['', 'Subtotal:', f'${rate:,.2f}'],
        ['', 'Tax (0%):', '$0.00'],
        ['', 'TOTAL:', f'${rate:,.2f}'],
    ]
    
    shipment_table = Table(shipment_data, colWidths=[2.5*inch, 2.5*inch, 1.5*inch])
    shipment_table.setStyle(TableStyle([
        # Header row
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3498db')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('FONT', (0, 0), (-1, 0), 'Helvetica-Bold', 11),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        
        # Data rows
        ('FONT', (0, 1), (-1, -4), 'Helvetica', 10),
        ('FONT', (0, -3), (-1, -1), 'Helvetica-Bold', 11),
        ('ALIGN', (2, 1), (2, -1), 'RIGHT'),
        ('ALIGN', (1, -3), (1, -1), 'RIGHT'),
        
        # Total row highlight
        ('BACKGROUND', (1, -1), (-1, -1), colors.HexColor('#ecf0f1')),
        ('FONT', (0, -1), (-1, -1), 'Helvetica-Bold', 12),
        ('TEXTCOLOR', (0, -1), (-1, -1), colors.HexColor('#2c3e50')),
        
        # Borders
        ('GRID', (0, 0), (-1, -4), 1, colors.HexColor('#bdc3c7')),
        ('LINEABOVE', (1, -3), (-1, -1), 1, colors.HexColor('#bdc3c7')),
        ('LINEBELOW', (1, -1), (-1, -1), 2, colors.HexColor('#2c3e50')),
        
        # Padding
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    
    elements.append(shipment_table)
    elements.append(Spacer(1, 0.5*inch))
    
    # Additional notes
    if additional_notes:
        notes_style = ParagraphStyle(
            'Notes',
            parent=styles['Normal'],
            fontSize=9,
            textColor=colors.HexColor('#7f8c8d'),
            spaceAfter=10
        )
        notes = Paragraph(f"<b>Notes:</b><br/>{additional_notes}", notes_style)
        elements.append(notes)
    
    # Footer
    footer_style = ParagraphStyle(
        'Footer',
        parent=styles['Normal'],
        fontSize=8,
        textColor=colors.HexColor('#95a5a6'),
        alignment=TA_CENTER
    )
    
    footer = Paragraph(
        "Thank you for choosing BullShip Logistics!<br/>"
        "For questions, please contact info@bullship.example",
        footer_style
    )
    elements.append(Spacer(1, 0.5*inch))
    elements.append(footer)
    
    # Build PDF
    doc.build(elements)
    print(f"Invoice PDF generated: {output_path}", flush=True)
    return output_path


if __name__ == "__main__":
    # Test invoice generation
    test_path = "test_invoice.pdf"
    generate_invoice_pdf(
        output_path=test_path,
        customer_name="John Doe",
        phone_number="+49 151 5333 4646",
        origin="Hamburg, Germany",
        destination="Shanghai, China",
        container_type="40' HC Container",
        rate=2500.00,
        additional_notes="Estimated delivery: 30-35 days. Payment due within 14 days."
    )
    print(f"Test invoice created: {test_path}")
