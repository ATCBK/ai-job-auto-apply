"""
工具函数模块
"""
from pathlib import Path
from typing import Dict, Optional
import re


def ensure_dir(path: Path) -> Path:
    """确保目录存在，返回路径"""
    path.mkdir(parents=True, exist_ok=True)
    return path


def clean_email(email: Optional[str]) -> str:
    """清理和验证邮箱地址"""
    if not email or email in ["", "无", "未找到", "待查", "N/A", None]:
        return "待查"
    email = str(email).strip()
    # 基本邮箱格式验证
    if "@" not in email:
        return "待查"
    # 简单的邮箱正则验证
    email_pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    if not re.match(email_pattern, email):
        return "待查"
    return email


def clean_website(website: Optional[str]) -> str:
    """清理网站URL"""
    if not website or str(website).strip() == "":
        return ""
    website = str(website).strip()
    # 添加https前缀
    if website and not website.startswith("http"):
        website = "https://" + website
    return website


def parse_email_content(content: str) -> Dict[str, str]:
    """
    解析邮件文件内容，提取主题和正文

    文件格式:
    主题：[邮件主题]
    ---
    [邮件正文]
    """
    lines = content.split("\n")

    subject = ""
    body_lines = []
    in_body = False

    for line in lines:
        if line.startswith("主题：") or line.startswith("主题:"):
            subject = line.replace("主题：", "").replace("主题:", "").strip()
        elif line.strip() == "---":
            in_body = True
        elif in_body:
            body_lines.append(line)

    return {"subject": subject, "body": "\n".join(body_lines).strip()}


def sanitize_filename(name: str) -> str:
    """将字符串转换为安全的文件名"""
    # 替换不安全字符
    unsafe_chars = r'[<>:"/\\|?*]'
    safe_name = re.sub(unsafe_chars, "_", name)
    # 移除首尾空格
    safe_name = safe_name.strip()
    # 限制长度
    if len(safe_name) > 200:
        safe_name = safe_name[:200]
    return safe_name


def format_greeting(template: str, **kwargs) -> str:
    """格式化问候语模板"""
    try:
        return template.format(**kwargs)
    except KeyError:
        # 如果模板中有未提供的变量，返回原模板
        return template
