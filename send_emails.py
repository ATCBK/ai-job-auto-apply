import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path
from dotenv import load_dotenv
from typing import Dict

load_dotenv()


class EmailSender:
    def __init__(self):
        self.sender_email = os.getenv("EMAIL_SENDER")
        self.sender_password = os.getenv("EMAIL_PASSWORD")
        self.smtp_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
        self.smtp_port = int(os.getenv("SMTP_PORT", "587"))

    def send_application(
        self,
        recipient_email: str,
        subject: str,
        body: str,
        resume_path: Path,
        company_name: str
    ) -> bool:
        """Send application email with resume attachment"""

        try:
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.sender_email
            msg['To'] = recipient_email
            msg['Subject'] = subject

            # Add body
            msg.attach(MIMEText(body, 'plain', 'utf-8'))

            # Attach resume
            if resume_path.exists():
                with open(resume_path, 'rb') as file:
                    part = MIMEBase('application', 'octet-stream')
                    part.set_payload(file.read())
                    encoders.encode_base64(part)
                    part.add_header(
                        'Content-Disposition',
                        f'attachment; filename= 滕昌保_AI开发工程师_{company_name}.md'
                    )
                    msg.attach(part)

            # Connect and send
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.sender_email, self.sender_password)
                server.send_message(msg)

            print(f"  ✓ Email sent to {recipient_email}")
            return True

        except Exception as e:
            print(f"  ✗ Failed to send email to {recipient_email}: {e}")
            return False


class BatchEmailSender:
    def __init__(self):
        self.email_sender = EmailSender()
        self.output_dir = Path("generated_emails")
        self.sent_log = Path("sent_emails.txt")

    def parse_email_file(self, email_file: Path) -> Dict[str, str]:
        """Parse email file to extract subject and body"""
        content = email_file.read_text(encoding='utf-8')
        lines = content.split('\n')

        subject = ""
        body_lines = []
        in_body = False

        for line in lines:
            if line.startswith("主题："):
                subject = line.replace("主题：", "").strip()
            elif line.strip() == "---":
                in_body = True
            elif in_body:
                body_lines.append(line)

        return {
            "subject": subject,
            "body": "\n".join(body_lines).strip()
        }

    def send_all(self, dry_run: bool = False):
        """Send all generated emails"""
        print("=== Batch Email Sender ===\n")

        if not self.output_dir.exists():
            print("Error: No generated emails found. Run main.py first.")
            return

        sent_companies = []
        if self.sent_log.exists():
            sent_companies = self.sent_log.read_text(encoding='utf-8').split('\n')

        company_dirs = [d for d in self.output_dir.iterdir() if d.is_dir()]

        for company_dir in company_dirs:
            company_name = company_dir.name

            if company_name in sent_companies:
                print(f"[Skip] {company_name} - Already sent")
                continue

            # Load files
            email_file = company_dir / "email.txt"
            resume_file = company_dir / "resume.md"
            company_info_file = company_dir / "company_info.json"

            if not all([email_file.exists(), resume_file.exists(), company_info_file.exists()]):
                print(f"[Skip] {company_name} - Missing files")
                continue

            # Parse email
            import json
            company_info = json.loads(company_info_file.read_text(encoding='utf-8'))
            recipient_email = company_info.get('招聘邮箱')

            if not recipient_email or recipient_email == '':
                print(f"[Skip] {company_name} - No email address")
                continue

            email_data = self.parse_email_file(email_file)

            print(f"\n[Processing] {company_name}")
            print(f"  To: {recipient_email}")
            print(f"  Subject: {email_data['subject']}")

            if dry_run:
                print("  [DRY RUN - Not actually sending]")
                continue

            # Confirm before sending
            confirm = input("  Send this email? (y/n): ").strip().lower()
            if confirm != 'y':
                print("  Skipped by user")
                continue

            # Send
            success = self.email_sender.send_application(
                recipient_email=recipient_email,
                subject=email_data['subject'],
                body=email_data['body'],
                resume_path=resume_file,
                company_name=company_name
            )

            if success:
                # Log sent
                with open(self.sent_log, 'a', encoding='utf-8') as f:
                    f.write(f"{company_name}\n")

                print(f"  Logged to {self.sent_log}")

        print("\n=== Done! ===")


if __name__ == "__main__":
    import sys

    sender = BatchEmailSender()

    if "--dry-run" in sys.argv:
        print("Running in DRY RUN mode (no emails will be sent)\n")
        sender.send_all(dry_run=True)
    else:
        sender.send_all(dry_run=False)
