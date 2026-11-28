"""
邮件发送模块
"""
import json
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path
from typing import Optional, List, Dict, Any

from ai_job_apply.core.config import get_config
from ai_job_apply.utils.helpers import parse_email_content


class EmailSender:
    """邮件发送器"""

    def __init__(self):
        config = get_config()
        self.sender_email = config.email_sender
        self.sender_password = config.email_password
        self.smtp_server = config.smtp_server
        self.smtp_port = config.smtp_port

    def send_email(
        self,
        recipient_email: str,
        subject: str,
        body: str,
        attachments: Optional[List[Path]] = None,
        attachment_names: Optional[List[str]] = None,
    ) -> bool:
        """发送邮件"""
        if not self.sender_email or not self.sender_password:
            raise ValueError("邮件配置不完整，请配置 email.sender 和 email.password")

        try:
            # 创建邮件
            msg = MIMEMultipart()
            msg["From"] = self.sender_email
            msg["To"] = recipient_email
            msg["Subject"] = subject

            # 添加正文
            msg.attach(MIMEText(body, "plain", "utf-8"))

            # 添加附件
            if attachments:
                for i, attachment_path in enumerate(attachments):
                    if attachment_path.exists():
                        with open(attachment_path, "rb") as file:
                            part = MIMEBase("application", "octet-stream")
                            part.set_payload(file.read())
                            encoders.encode_base64(part)

                            # 使用自定义名称或原始文件名
                            filename = (
                                attachment_names[i]
                                if attachment_names and i < len(attachment_names)
                                else attachment_path.name
                            )
                            part.add_header("Content-Disposition", f"attachment; filename= {filename}")
                            msg.attach(part)

            # 连接并发送
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.sender_email, self.sender_password)
                server.send_message(msg)

            return True

        except Exception as e:
            raise RuntimeError(f"发送邮件失败: {e}")


class BatchEmailSender:
    """批量邮件发送器"""

    def __init__(self):
        self.email_sender = EmailSender()
        config = get_config()
        self.output_dir = config.output_dir / "generated_emails"
        self.sent_log = config.data_dir / "sent_emails.txt"

    def _load_sent_log(self) -> List[str]:
        """加载已发送记录"""
        if self.sent_log.exists():
            return self.sent_log.read_text(encoding="utf-8").strip().split("\n")
        return []

    def _add_to_sent_log(self, company_name: str):
        """记录已发送"""
        with open(self.sent_log, "a", encoding="utf-8") as f:
            f.write(f"{company_name}\n")

    def get_pending_emails(self) -> List[Dict[str, Any]]:
        """获取待发送的邮件列表"""
        if not self.output_dir.exists():
            return []

        sent_companies = self._load_sent_log()
        pending = []

        for company_dir in self.output_dir.iterdir():
            if not company_dir.is_dir():
                continue

            company_name = company_dir.name

            if company_name in sent_companies:
                continue

            email_file = company_dir / "email.txt"
            resume_file = company_dir / "resume.md"
            company_info_file = company_dir / "company_info.json"

            if not all([email_file.exists(), company_info_file.exists()]):
                continue

            company_info = json.loads(company_info_file.read_text(encoding="utf-8"))
            recipient_email = company_info.get("招聘邮箱")

            if not recipient_email or recipient_email in ["", "待查"]:
                continue

            email_data = parse_email_content(email_file.read_text(encoding="utf-8"))

            pending.append(
                {
                    "company_name": company_name,
                    "recipient_email": recipient_email,
                    "subject": email_data["subject"],
                    "body": email_data["body"],
                    "resume_path": resume_file if resume_file.exists() else None,
                    "company_info": company_info,
                }
            )

        return pending

    def send_one(
        self,
        company_name: str,
        recipient_email: str,
        subject: str,
        body: str,
        resume_path: Optional[Path] = None,
        dry_run: bool = False,
    ) -> bool:
        """发送单封邮件"""
        if dry_run:
            return True

        attachments = [resume_path] if resume_path else None
        attachment_names = [f"简历_{company_name}.md"] if resume_path else None

        success = self.email_sender.send_email(
            recipient_email=recipient_email,
            subject=subject,
            body=body,
            attachments=attachments,
            attachment_names=attachment_names,
        )

        if success:
            self._add_to_sent_log(company_name)

        return success

    def send_all(
        self, dry_run: bool = False, confirm_each: bool = True, callback=None
    ) -> Dict[str, List[str]]:
        """发送所有待发邮件"""
        pending = self.get_pending_emails()
        results = {"sent": [], "skipped": [], "failed": []}

        for email_info in pending:
            company_name = email_info["company_name"]

            if callback:
                action = callback(email_info)
                if action == "skip":
                    results["skipped"].append(company_name)
                    continue
                elif action == "stop":
                    break

            try:
                success = self.send_one(
                    company_name=company_name,
                    recipient_email=email_info["recipient_email"],
                    subject=email_info["subject"],
                    body=email_info["body"],
                    resume_path=email_info.get("resume_path"),
                    dry_run=dry_run,
                )

                if success:
                    results["sent"].append(company_name)
                else:
                    results["failed"].append(company_name)

            except Exception as e:
                results["failed"].append(f"{company_name}: {e}")

        return results
