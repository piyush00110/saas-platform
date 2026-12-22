"""Email service."""
from typing import Optional, List, Dict, Any
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders

from app.core.config import get_settings


settings = get_settings()


class EmailService:
    """Email service for sending transactional emails."""
    
    def __init__(self):
        self.smtp_host = settings.SMTP_HOST
        self.smtp_port = settings.SMTP_PORT
        self.smtp_user = settings.SMTP_USER
        self.smtp_password = settings.SMTP_PASSWORD
        self.from_email = settings.EMAIL_FROM
        self.from_name = settings.EMAIL_FROM_NAME
    
    def _send_email(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        text_content: Optional[str] = None,
        attachments: Optional[List[Dict[str, Any]]] = None,
    ) -> bool:
        """Send email via SMTP."""
        if settings.ENVIRONMENT == "development" and not settings.SMTP_PASSWORD:
            # Log instead of sending in development
            print(f"[EMAIL] To: {to_email}, Subject: {subject}")
            return True
        
        try:
            msg = MIMEMultipart("alternative")
            msg["From"] = f"{self.from_name} <{self.from_email}>"
            msg["To"] = to_email
            msg["Subject"] = subject
            
            if text_content:
                msg.attach(MIMEText(text_content, "plain"))
            msg.attach(MIMEText(html_content, "html"))
            
            if attachments:
                for attachment in attachments:
                    part = MIMEBase("application", "octet-stream")
                    part.set_payload(attachment["content"])
                    encoders.encode_base64(part)
                    part.add_header(
                        "Content-Disposition",
                        f'attachment; filename="{attachment["filename"]}"',
                    )
                    msg.attach(part)
            
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)
            
            return True
        except Exception as e:
            print(f"[EMAIL ERROR] Failed to send email: {e}")
            return False
    
    async def send_welcome_email(self, to_email: str, name: str) -> bool:
        """Send welcome email after registration."""
        subject = f"Welcome to {settings.APP_NAME}!"
        html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;">
            <h1 style="color: #2563eb;">Welcome to {settings.APP_NAME}!</h1>
            <p>Hi {name},</p>
            <p>Thank you for joining {settings.APP_NAME}. We're excited to help you build your online store!</p>
            <p>Get started by <a href="{settings.APP_URL}/dashboard" style="color: #2563eb;">creating your store</a>.</p>
            <hr style="margin: 30px 0; border: none; border-top: 1px solid #e5e7eb;">
            <p style="color: #6b7280; font-size: 14px;">If you have any questions, just reply to this email.</p>
        </body>
        </html>
        """
        return self._send_email(to_email, subject, html)
    
    async def send_email_verification(self, to_email: str, name: str, verification_url: str) -> bool:
        """Send email verification link."""
        subject = f"Verify your email - {settings.APP_NAME}"
        html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;">
            <h1 style="color: #2563eb;">Verify your email</h1>
            <p>Hi {name},</p>
            <p>Please click the button below to verify your email address:</p>
            <p style="text-align: center; margin: 30px 0;">
                <a href="{verification_url}" style="background: #2563eb; color: white; padding: 14px 28px; text-decoration: none; border-radius: 6px; display: inline-block;">
                    Verify Email
                </a>
            </p>
            <p>Or copy this link: <a href="{verification_url}">{verification_url}</a></p>
            <p style="color: #6b7280; font-size: 14px;">This link expires in 24 hours.</p>
        </body>
        </html>
        """
        return self._send_email(to_email, subject, html)
    
    async def send_password_reset(self, to_email: str, name: str, reset_url: str) -> bool:
        """Send password reset link."""
        subject = f"Reset your password - {settings.APP_NAME}"
        html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;">
            <h1 style="color: #2563eb;">Reset your password</h1>
            <p>Hi {name},</p>
            <p>You requested to reset your password. Click the button below:</p>
            <p style="text-align: center; margin: 30px 0;">
                <a href="{reset_url}" style="background: #dc2626; color: white; padding: 14px 28px; text-decoration: none; border-radius: 6px; display: inline-block;">
                    Reset Password
                </a>
            </p>
            <p>Or copy this link: <a href="{reset_url}">{reset_url}</a></p>
            <p style="color: #dc2626; font-size: 14px;">This link expires in 1 hour. If you didn't request this, please ignore.</p>
        </body>
        </html>
        """
        return self._send_email(to_email, subject, html)
    
    async def send_order_confirmation(
        self,
        to_email: str,
        customer_name: str,
        order_number: str,
        order_total: int,
        items: List[Dict[str, Any]],
        store_name: str,
    ) -> bool:
        """Send order confirmation email."""
        subject = f"Order confirmed - {order_number} - {store_name}"
        
        items_html = ""
        for item in items:
            items_html += f"""
            <tr>
                <td style="padding: 12px; border-bottom: 1px solid #e5e7eb;">{item['name']}</td>
                <td style="padding: 12px; border-bottom: 1px solid #e5e7eb; text-align: center;">{item['quantity']}</td>
                <td style="padding: 12px; border-bottom: 1px solid #e5e7eb; text-align: right;">₹{item['total']/100:.2f}</td>
            </tr>
            """
        
        html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;">
            <h1 style="color: #2563eb;">Order Confirmed!</h1>
            <p>Hi {customer_name},</p>
            <p>Thank you for your order at <strong>{store_name}</strong>.</p>
            <p><strong>Order Number:</strong> {order_number}</p>
            
            <table style="width: 100%; border-collapse: collapse; margin: 20px 0;">
                <thead>
                    <tr style="background: #f3f4f6;">
                        <th style="padding: 12px; text-align: left; border-bottom: 2px solid #e5e7eb;">Item</th>
                        <th style="padding: 12px; text-align: center; border-bottom: 2px solid #e5e7eb;">Qty</th>
                        <th style="padding: 12px; text-align: right; border-bottom: 2px solid #e5e7eb;">Total</th>
                    </tr>
                </thead>
                <tbody>
                    {items_html}
                </tbody>
                <tfoot>
                    <tr>
                        <td colspan="2" style="padding: 12px; text-align: right; font-weight: bold;">Total:</td>
                        <td style="padding: 12px; text-align: right; font-weight: bold;">₹{order_total/100:.2f}</td>
                    </tr>
                </tfoot>
            </table>
            
            <p>We'll notify you when your order ships.</p>
        </body>
        </html>
        """
        return self._send_email(to_email, subject, html)
    
    async def send_order_status_update(
        self,
        to_email: str,
        customer_name: str,
        order_number: str,
        old_status: str,
        new_status: str,
        store_name: str,
        tracking_url: Optional[str] = None,
    ) -> bool:
        """Send order status update email."""
        status_messages = {
            "confirmed": "Your order has been confirmed.",
            "processing": "Your order is being processed.",
            "packed": "Your order has been packed.",
            "shipped": "Your order has been shipped!",
            "delivered": "Your order has been delivered.",
            "cancelled": "Your order has been cancelled.",
        }
        
        subject = f"Order update - {order_number} - {store_name}"
        html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;">
            <h1 style="color: #2563eb;">Order Status Update</h1>
            <p>Hi {customer_name},</p>
            <p>Your order <strong>{order_number}</strong> at <strong>{store_name}</strong> has been updated.</p>
            <p style="font-size: 18px; font-weight: bold; color: #2563eb;">{status_messages.get(new_status, f"Status changed to {new_status}")}</p>
            {f'<p><a href="{tracking_url}" style="color: #2563eb;">Track your order</a></p>' if tracking_url else ''}
        </body>
        </html>
        """
        return self._send_email(to_email, subject, html)
    
    async def send_subscription_invoice(
        self,
        to_email: str,
        name: str,
        plan_name: str,
        amount: int,
        invoice_url: str,
    ) -> bool:
        """Send subscription invoice email."""
        subject = f"Invoice for {plan_name} plan - {settings.APP_NAME}"
        html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;">
            <h1 style="color: #2563eb;">Subscription Invoice</h1>
            <p>Hi {name},</p>
            <p>Thank you for your subscription to the <strong>{plan_name}</strong> plan.</p>
            <p><strong>Amount:</strong> ₹{amount/100:.2f}</p>
            <p><a href="{invoice_url}" style="color: #2563eb;">View/Download Invoice</a></p>
        </body>
        </html>
        """
        return self._send_email(to_email, subject, html)