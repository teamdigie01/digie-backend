import smtplib
from email.message import EmailMessage
from app.config.config import settings
from datetime import datetime


class EmailService:
    def __init__(self):
        if not all(
            [
                settings.SMTP_HOST,
                settings.SMTP_PORT,
                settings.SMTP_FROM_EMAIL,
                settings.SMTP_PASSWORD,
            ]
        ):
            raise ValueError("SMTP configuration is incomplete")
        self.host = settings.SMTP_HOST
        self.port = settings.SMTP_PORT
        self.username = settings.SMTP_FROM_EMAIL
        self.password = settings.SMTP_PASSWORD

    def _send(self, to_email: str, subject: str, html_content: str):
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = self.username
        msg["To"] = to_email
        msg.add_alternative(html_content, subtype="html")

        try:
            if self.port == 465:
                with smtplib.SMTP_SSL(self.host, self.port) as server:
                    server.login(self.username, self.password)
                    server.send_message(msg)
            else:
                with smtplib.SMTP(self.host, self.port) as server:
                    server.ehlo()
                    server.starttls()
                    server.ehlo()
                    server.login(self.username, self.password)
                    server.send_message(msg)
            return True
        except Exception as e:
            print(f"Failed to send email to {to_email}: {e}")
            return False

    def send_password_email(self, to_email: str, password: str):
        subject = "Your Account Password"
        logo_url = "https://raw.githubusercontent.com/mettatech-pego/public-assets/main/logos/logo.png"
        current_year = datetime.utcnow().year

        html_content = f"""
        <html>
        <body style="font-family: Arial, sans-serif; background-color: #ffffff; color: #333; padding: 20px;">
            <div style="max-width: 600px; margin: auto; border: 1px solid #eee; border-radius: 10px; overflow: hidden;">
                <div style="background-color: #ffffff; padding: 20px; text-align: center;">
                    <img src="{logo_url}" alt="Logo" style="width: 100px; margin-bottom: 10px;">
                    <h2 style="color: #107272; margin: 0;">Welcome to DIGIE</h2>
                </div>
                <div style="padding: 30px;">
                    <p style="font-size: 16px;">Hello,</p>
                    <p style="font-size: 15px; line-height: 1.6;">
                        An account has been successfully created for you. Below is your temporary password:
                    </p>
                    <p style="text-align: center; background-color: #f6f6f6; padding: 15px; border-radius: 8px; font-size: 18px; color: #107272; font-weight: bold;">
                        {password}
                    </p>
                    <p style="font-size: 15px; line-height: 1.6;">
                        Please log in and change it immediately for security reasons.
                    </p>
                    <p style="font-size: 14px; color: #777; margin-top: 30px;">
                        If you didn’t request this email, you can safely ignore it.
                    </p>
                </div>
                <div style="background-color: #107272; color: white; text-align: center; padding: 10px; font-size: 13px;">
                    &copy; {current_year} DIGIE. All rights reserved.
                </div>
            </div>
        </body>
        </html>
        """

        return self._send(to_email, subject, html_content)

    def send_welcome_email(self, to_email: str, account_number: str, password: str):
        """
        Sends the newly created customer their login credentials.
        """
        subject = "Welcome to DIGIE - Your Account Details"
        logo_url = "https://raw.githubusercontent.com/mettatech-pego/public-assets/main/logos/logo.png"
        current_year = datetime.utcnow().year

        html_content = f"""
        <html>
        <body style="font-family: Arial, sans-serif; background-color: #ffffff; color: #333; padding: 20px;">
            <div style="max-width: 600px; margin: auto; border: 1px solid #eee; border-radius: 10px; overflow: hidden;">
                <div style="background-color: #ffffff; padding: 20px; text-align: center;">
                    <img src="{logo_url}" alt="Logo" style="width: 100px; margin-bottom: 10px;">
                    <h2 style="color: #107272; margin: 0;">Welcome to DIGIE</h2>
                </div>
                <div style="padding: 30px;">
                    <p style="font-size: 16px;">Hello,</p>
                    <p style="font-size: 15px; line-height: 1.6;">
                        Your account has been successfully created by an agent. Here are your login credentials:
                    </p>
                    
                    <p style="font-size: 15px; margin-top: 20px; margin-bottom: 5px;"><strong>Your Account Number (Username):</strong></p>
                    <p style="text-align: center; background-color: #f6f6f6; padding: 15px; border-radius: 8px; font-size: 18px; color: #107272; font-weight: bold; letter-spacing: 1px;">
                        {account_number}
                    </p>

                    <p style="font-size: 15px; margin-top: 20px; margin-bottom: 5px;"><strong>Your Temporary Password:</strong></p>
                    <p style="text-align: center; background-color: #f6f6f6; padding: 15px; border-radius: 8px; font-size: 18px; color: #107272; font-weight: bold; letter-spacing: 1px;">
                        {password}
                    </p>
                    
                    <p style="font-size: 15px; line-height: 1.6; margin-top: 20px;">
                        Please log in and change it immediately for security reasons.
                    </p>
                    <p style="font-size: 14px; color: #777; margin-top: 30px;">
                        If you didn’t request this email, please contact your agent.
                    </p>
                </div>
                <div style="background-color: #107272; color: white; text-align: center; padding: 10px; font-size: 13px;">
                    &copy; {current_year} DIGIE. All rights reserved.
                </div>
            </div>
        </body>
        </html>
        """

        return self._send(to_email, subject, html_content)
