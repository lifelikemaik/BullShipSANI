"""
Email service using Resend for sending quote emails with PDF attachments.
"""

import os
import logging
import base64
from decimal import Decimal
from io import BytesIO
from typing import Optional

import resend
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_RIGHT

# Configure logging
logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Resend Configuration - From environment variables only
RESEND_API_KEY = os.getenv("RESEND_API_KEY", "")
RESEND_FROM_EMAIL = os.getenv("RESEND_FROM_EMAIL", "BullShip Quotes <noreply@example.com>")

# Initialize Resend
if RESEND_API_KEY:
    resend.api_key = RESEND_API_KEY
    logger.info("=" * 80)
    logger.info("RESEND EMAIL SERVICE CONFIGURATION")
    logger.info("=" * 80)
    logger.info(f"RESEND_API_KEY: {'*' * 20}...{RESEND_API_KEY[-4:] if len(RESEND_API_KEY) > 4 else 'NOT SET'}")
    logger.info(f"RESEND_FROM_EMAIL: {RESEND_FROM_EMAIL}")
    logger.info("=" * 80)
else:
    logger.error("⚠️  CRITICAL: RESEND_API_KEY is not set! Email sending will fail.")


def format_currency(amount: Decimal, currency: str = "USD") -> str:
    """Format a decimal amount as currency."""
    return f"{currency} {amount:,.2f}"


def generate_quote_pdf(quote_request, sent_quote) -> BytesIO:
    """
    Generate a PDF quote document.
    
    Args:
        quote_request: The original quote request
        sent_quote: The generated quote with line items
    
    Returns:
        BytesIO buffer containing the PDF
    """
    logger.info(f"📄 Generating PDF for quote #{sent_quote.id}")
    
    try:
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=0.5*inch, bottomMargin=0.5*inch)
        story = []
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1e40af'),
            spaceAfter=30,
            alignment=TA_CENTER,
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=14,
            textColor=colors.HexColor('#1e40af'),
            spaceAfter=12,
        )
        
        # Title
        story.append(Paragraph("🚢 BullShip Freight Quote", title_style))
        story.append(Spacer(1, 0.3*inch))
        
        # Quote Information
        story.append(Paragraph("Quote Information", heading_style))
        info_data = [
            ['Quote ID:', f"#{sent_quote.id}"],
            ['Date:', sent_quote.sent_at.strftime('%B %d, %Y')],
            ['Customer:', quote_request.sender_email],
        ]
        info_table = Table(info_data, colWidths=[2*inch, 4*inch])
        info_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#374151')),
            ('TEXTCOLOR', (1, 0), (1, -1), colors.HexColor('#6b7280')),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        story.append(info_table)
        story.append(Spacer(1, 0.3*inch))
        
        # Line Items
        story.append(Paragraph("Shipment Details", heading_style))
        
        # Table header
        line_items_data = [
            ['Origin', 'Destination', 'Mode', 'Transit', 'Rate']
        ]
        
        # Add line items
        for item in sent_quote.line_items:
            line_items_data.append([
                item.origin,
                item.destination,
                item.mode.upper(),
                f"{item.transit_days} days" if item.transit_days else "TBD",
                format_currency(item.total, sent_quote.currency)
            ])
        
        line_items_table = Table(line_items_data, colWidths=[1.5*inch, 1.5*inch, 0.8*inch, 0.8*inch, 1.2*inch])
        line_items_table.setStyle(TableStyle([
            # Header row
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e40af')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('TOPPADDING', (0, 0), (-1, 0), 12),
            
            # Data rows
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('TEXTCOLOR', (0, 1), (-1, -1), colors.HexColor('#374151')),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('ALIGN', (-1, 0), (-1, -1), 'RIGHT'),  # Right-align rate column
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e5e7eb')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f9fafb')]),
            ('BOTTOMPADDING', (0, 1), (-1, -1), 10),
            ('TOPPADDING', (0, 1), (-1, -1), 10),
        ]))
        story.append(line_items_table)
        story.append(Spacer(1, 0.3*inch))
        
        # Total
        total_data = [
            ['Grand Total:', format_currency(sent_quote.grand_total, sent_quote.currency)]
        ]
        total_table = Table(total_data, colWidths=[4.8*inch, 1.2*inch])
        total_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 12),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#1e40af')),
            ('ALIGN', (0, 0), (0, 0), 'RIGHT'),
            ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
            ('LINEABOVE', (0, 0), (-1, 0), 2, colors.HexColor('#1e40af')),
            ('TOPPADDING', (0, 0), (-1, -1), 12),
        ]))
        story.append(total_table)
        
        # Notes
        if sent_quote.notes:
            story.append(Spacer(1, 0.3*inch))
            story.append(Paragraph("Additional Notes", heading_style))
            notes_style = ParagraphStyle(
                'Notes',
                parent=styles['Normal'],
                fontSize=9,
                textColor=colors.HexColor('#6b7280'),
            )
            story.append(Paragraph(sent_quote.notes, notes_style))
        
        # Build PDF
        doc.build(story)
        buffer.seek(0)
        
        logger.info(f"✅ PDF generated successfully: {len(buffer.getvalue())} bytes")
        return buffer
        
    except Exception as e:
        logger.error(f"❌ Error generating PDF: {e}")
        logger.exception("PDF generation error:")
        raise


def generate_quote_email_html(
    quote_request,
    sent_quote,
) -> str:
    """
    Generate HTML email content for the quote.
    
    Args:
        quote_request: The original quote request
        sent_quote: The generated quote with line items
    
    Returns:
        HTML string
    """
    logger.info(f"📝 Generating HTML email for quote #{sent_quote.id}")
    
    # Build line items HTML
    line_items_html = ""
    for item in sent_quote.line_items:
        line_items_html += f"""
        <tr>
            <td style="padding: 12px; border-bottom: 1px solid #e5e7eb;">{item.origin}</td>
            <td style="padding: 12px; border-bottom: 1px solid #e5e7eb;">{item.destination}</td>
            <td style="padding: 12px; border-bottom: 1px solid #e5e7eb; text-align: center;">{item.mode.upper()}</td>
            <td style="padding: 12px; border-bottom: 1px solid #e5e7eb; text-align: center;">{item.transit_days if item.transit_days else 'TBD'} days</td>
            <td style="padding: 12px; border-bottom: 1px solid #e5e7eb; text-align: right; font-weight: 600;">{format_currency(item.total, sent_quote.currency)}</td>
        </tr>
        """
    
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
    </head>
    <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; line-height: 1.6; color: #374151; margin: 0; padding: 0; background-color: #f3f4f6;">
        <div style="max-width: 600px; margin: 0 auto; background-color: #ffffff;">
            <!-- Header -->
            <div style="background: linear-gradient(135deg, #1e40af 0%, #3b82f6 100%); padding: 40px 20px; text-align: center;">
                <h1 style="color: #ffffff; margin: 0; font-size: 28px; font-weight: 700;">🚢 Your Freight Quote</h1>
                <p style="color: #e0e7ff; margin: 10px 0 0 0; font-size: 16px;">Quote #{sent_quote.id}</p>
            </div>
            
            <!-- Content -->
            <div style="padding: 40px 20px;">
                <p style="font-size: 16px; margin-bottom: 20px;">Hello,</p>
                
                <p style="font-size: 16px; margin-bottom: 20px;">Thank you for your inquiry! We're pleased to provide you with the following freight quote:</p>
                
                <!-- Quote Table -->
                <table style="width: 100%; border-collapse: collapse; margin: 30px 0; border: 1px solid #e5e7eb; border-radius: 8px; overflow: hidden;">
                    <thead>
                        <tr style="background-color: #1e40af;">
                            <th style="padding: 12px; text-align: left; color: #ffffff; font-weight: 600;">Origin</th>
                            <th style="padding: 12px; text-align: left; color: #ffffff; font-weight: 600;">Destination</th>
                            <th style="padding: 12px; text-align: center; color: #ffffff; font-weight: 600;">Mode</th>
                            <th style="padding: 12px; text-align: center; color: #ffffff; font-weight: 600;">Transit</th>
                            <th style="padding: 12px; text-align: right; color: #ffffff; font-weight: 600;">Rate</th>
                        </tr>
                    </thead>
                    <tbody>
                        {line_items_html}
                    </tbody>
                    <tfoot>
                        <tr style="background-color: #f9fafb;">
                            <td colspan="4" style="padding: 16px; text-align: right; font-weight: 700; font-size: 16px; color: #1e40af;">Grand Total:</td>
                            <td style="padding: 16px; text-align: right; font-weight: 700; font-size: 18px; color: #1e40af;">{format_currency(sent_quote.grand_total, sent_quote.currency)}</td>
                        </tr>
                    </tfoot>
                </table>
                
                {f'<div style="background-color: #eff6ff; border-left: 4px solid #3b82f6; padding: 16px; margin: 20px 0; border-radius: 4px;"><p style="margin: 0; font-size: 14px; color: #1e40af;"><strong>Note:</strong> {sent_quote.notes}</p></div>' if sent_quote.notes else ''}
                
                <p style="font-size: 16px; margin: 20px 0;">A detailed PDF quote is attached to this email for your records.</p>
                
                <p style="font-size: 16px; margin: 20px 0;">If you have any questions or would like to proceed with this shipment, please don't hesitate to contact us.</p>
                
                <p style="font-size: 16px; margin: 20px 0 0 0;">Best regards,<br><strong>BullShip Team</strong></p>
            </div>
            
            <!-- Footer -->
            <div style="background-color: #f9fafb; padding: 20px; text-align: center; border-top: 1px solid #e5e7eb;">
                <p style="margin: 0; font-size: 12px; color: #6b7280;">This quote is valid for 7 days from the date of issue.</p>
                <p style="margin: 10px 0 0 0; font-size: 12px; color: #9ca3af;">© 2026 BullShip. All rights reserved.</p>
            </div>
        </div>
    </body>
    </html>
    """
    
    logger.info(f"✅ HTML email generated: {len(html)} characters")
    return html


def send_quote_email(
    to_email: str,
    subject: str,
    quote_request,
    sent_quote,
) -> dict:
    """
    Send a quote email using Resend with PDF attachment.

    Args:
        to_email: Recipient email address
        subject: Email subject line
        quote_request: The original quote request
        sent_quote: The generated quote with line items

    Returns:
        dict with 'success' boolean and 'message' or 'id'
    """
    logger.info("=" * 80)
    logger.info(f"📧 STARTING EMAIL SEND PROCESS")
    logger.info("=" * 80)
    logger.info(f"To: {to_email}")
    logger.info(f"Subject: RE: {subject} - Your Freight Quote")
    logger.info(f"Quote ID: {sent_quote.id}")
    logger.info(f"Quote Request ID: {sent_quote.quote_request_id}")
    
    # Validate configuration
    if not RESEND_API_KEY:
        logger.error("❌ RESEND_API_KEY not set, email cannot be sent")
        return {"success": False, "message": "RESEND_API_KEY not configured"}
    
    if not to_email:
        logger.error("❌ Recipient email address is empty")
        return {"success": False, "message": "Recipient email address is required"}
    
    logger.info("✅ Configuration validation passed")

    try:
        # Generate HTML content
        logger.info("📝 Generating HTML email content...")
        html_content = generate_quote_email_html(quote_request, sent_quote)
        logger.info(f"✅ HTML content generated: {len(html_content)} characters")
        
        # Generate PDF
        logger.info("📄 Generating PDF attachment...")
        pdf_buffer = generate_quote_pdf(quote_request, sent_quote)
        pdf_bytes = pdf_buffer.getvalue()
        pdf_base64 = base64.b64encode(pdf_bytes).decode('utf-8')
        pdf_filename = f"bullship-quote-{sent_quote.id}.pdf"
        logger.info(f"✅ PDF generated: {pdf_filename} ({len(pdf_bytes)} bytes)")
        
        # Send email via Resend
        logger.info(f"📤 Sending email via Resend...")
        logger.info(f"   From: {RESEND_FROM_EMAIL}")
        logger.info(f"   To: {to_email}")
        logger.info(f"   Subject: RE: {subject} - Your Freight Quote")
        
        params = {
            "from": RESEND_FROM_EMAIL,
            "to": [to_email],
            "subject": f"RE: {subject} - Your Freight Quote",
            "html": html_content,
            "attachments": [
                {
                    "filename": pdf_filename,
                    "content": pdf_base64,
                }
            ],
        }
        
        email_result = resend.Emails.send(params)
        
        logger.info("=" * 80)
        logger.info(f"✅ EMAIL SENT SUCCESSFULLY!")
        logger.info(f"   Resend ID: {email_result['id']}")
        logger.info("=" * 80)
        
        return {"success": True, "id": email_result["id"]}
        
    except Exception as e:
        logger.error("=" * 80)
        logger.error("❌ UNEXPECTED ERROR SENDING EMAIL")
        logger.error("=" * 80)
        logger.error(f"Error type: {type(e).__name__}")
        logger.error(f"Error message: {str(e)}")
        logger.error(f"To: {to_email}")
        logger.error(f"Quote ID: {sent_quote.id}")
        logger.exception("Full traceback:")
        logger.error("=" * 80)
        return {"success": False, "message": f"Unexpected error: {str(e)}"}
