#!/usr/bin/env python3
"""
AI Job Apply - 求职自动化命令行工具

命令行界面使用 Click 库实现，支持以下功能：
- 配置管理
- 公司列表管理
- 邮件生成和发送
- 投递追踪
- Boss直聘自动投递
"""
import sys
from pathlib import Path
from typing import Optional

import click

from ai_job_apply import __version__


# 彩色输出辅助函数
def echo_success(message: str):
    """输出成功信息（绿色）"""
    click.echo(click.style(f"[OK] {message}", fg="green"))


def echo_error(message: str):
    """输出错误信息（红色）"""
    click.echo(click.style(f"[ERROR] {message}", fg="red"), err=True)


def echo_warning(message: str):
    """输出警告信息（黄色）"""
    click.echo(click.style(f"[WARN] {message}", fg="yellow"))


def echo_info(message: str):
    """输出提示信息（蓝色）"""
    click.echo(click.style(f"[INFO] {message}", fg="blue"))


def echo_verbose(message: str, verbose: bool):
    """仅在详细模式下输出"""
    if verbose:
        click.echo(click.style(f"[DEBUG] {message}", fg="cyan"))


# 全局上下文对象
class Context:
    """CLI上下文，存储全局配置"""

    def __init__(self):
        self.verbose = False
        self.config_path: Optional[Path] = None
        self._config = None

    @property
    def config(self):
        """延迟加载配置"""
        if self._config is None:
            from ai_job_apply.core.config import init_config
            self._config = init_config(self.config_path)
        return self._config


pass_context = click.make_pass_decorator(Context, ensure=True)


# =============================================================================
# 主命令组
# =============================================================================
@click.group(invoke_without_command=True)
@click.option(
    "--version", "-V",
    is_flag=True,
    help="显示版本号"
)
@click.option(
    "--verbose", "-v",
    is_flag=True,
    help="显示详细输出"
)
@click.option(
    "--config", "-c",
    type=click.Path(exists=False, path_type=Path),
    help="指定配置文件路径"
)
@click.pass_context
def main(ctx, version: bool, verbose: bool, config: Optional[Path]):
    """
    AI Job Apply - AI求职自动化工具

    自动生成定制化简历和求职邮件，支持批量发送和投递追踪。

    使用 --help 查看各子命令的详细帮助。
    """
    # 初始化上下文
    ctx.ensure_object(Context)
    ctx.obj.verbose = verbose
    ctx.obj.config_path = config

    if version:
        click.echo(f"ai-job-apply version {__version__}")
        ctx.exit(0)

    # 如果没有子命令，显示帮助
    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


# =============================================================================
# init - 初始化配置
# =============================================================================
@main.command("init")
@click.option(
    "--force", "-f",
    is_flag=True,
    help="强制覆盖已有配置"
)
@pass_context
def cmd_init(ctx: Context, force: bool):
    """初始化配置文件和目录结构"""
    from ai_job_apply.core.config import Config

    config_dir = Config.DEFAULT_CONFIG_DIR
    config_file = Config.DEFAULT_CONFIG_FILE

    # 检查是否已存在
    if config_file.exists() and not force:
        echo_warning(f"配置文件已存在: {config_file}")
        if not click.confirm("是否覆盖?"):
            echo_info("已取消")
            return

    echo_verbose(f"创建配置目录: {config_dir}", ctx.verbose)

    # 创建目录
    config_dir.mkdir(parents=True, exist_ok=True)
    (config_dir / "data").mkdir(exist_ok=True)
    (config_dir / "output").mkdir(exist_ok=True)
    (config_dir / "templates").mkdir(exist_ok=True)

    # 创建默认配置
    config = Config()
    config.save()

    echo_success(f"配置已初始化: {config_file}")
    echo_info("请编辑配置文件设置 API 密钥和邮箱信息")
    echo_info(f"配置目录: {config_dir}")

    # 创建示例简历模板
    template_file = config_dir / "templates" / "resume_template.md"
    if not template_file.exists():
        template_file.write_text(
            "# 个人简历\n\n请在此处填写您的简历模板...\n",
            encoding="utf-8"
        )
        echo_info(f"已创建简历模板: {template_file}")


# =============================================================================
# config - 配置管理命令组
# =============================================================================
@main.group("config")
def cmd_config():
    """配置管理"""
    pass


@cmd_config.command("show")
@click.option(
    "--section", "-s",
    help="只显示指定部分的配置"
)
@pass_context
def config_show(ctx: Context, section: Optional[str]):
    """显示当前配置"""
    import yaml

    config = ctx.config
    config_data = config._config

    if section:
        if section in config_data:
            click.echo(f"\n[{section}]")
            click.echo(yaml.dump(config_data[section], allow_unicode=True, default_flow_style=False))
        else:
            echo_error(f"配置部分不存在: {section}")
            echo_info(f"可用部分: {', '.join(config_data.keys())}")
    else:
        click.echo(f"\n配置文件: {config.config_path}")
        click.echo("-" * 50)

        # 隐藏敏感信息
        display_data = config_data.copy()
        if "openai" in display_data and "api_key" in display_data["openai"]:
            key = display_data["openai"]["api_key"]
            if key:
                display_data["openai"]["api_key"] = key[:8] + "..." + key[-4:] if len(key) > 12 else "***"
        if "email" in display_data and "password" in display_data["email"]:
            if display_data["email"]["password"]:
                display_data["email"]["password"] = "******"

        click.echo(yaml.dump(display_data, allow_unicode=True, default_flow_style=False))


@cmd_config.command("set")
@click.argument("key")
@click.argument("value")
@pass_context
def config_set(ctx: Context, key: str, value: str):
    """设置配置项

    KEY 格式: section.name 例如: openai.api_key

    示例:
        ai-job-apply config set openai.model gpt-4o
        ai-job-apply config set email.smtp_port 465
        ai-job-apply config set user.name 张三
    """
    config = ctx.config

    keys = key.split(".")
    if len(keys) < 2:
        echo_error("KEY 格式错误，应为: section.name")
        return

    # 类型转换
    if value.isdigit():
        value = int(value)
    elif value.lower() in ("true", "false"):
        value = value.lower() == "true"

    config.set(*keys, value=value)
    config.save()

    echo_success(f"已设置 {key} = {value}")


@cmd_config.command("path")
@pass_context
def config_path(ctx: Context):
    """显示配置文件路径"""
    config = ctx.config
    click.echo(f"配置文件: {config.config_path}")
    click.echo(f"数据目录: {config.data_dir}")
    click.echo(f"输出目录: {config.output_dir}")


# =============================================================================
# companies - 公司管理命令组
# =============================================================================
@main.group("companies")
def cmd_companies():
    """公司列表管理"""
    pass


@cmd_companies.command("list")
@click.option("--city", "-c", help="按城市筛选")
@click.option("--tier", "-t", type=int, help="按优先级筛选 (1-3)")
@click.option("--limit", "-n", type=int, default=50, help="显示数量限制")
@click.option("--format", "-f", "output_format", type=click.Choice(["table", "json", "csv"]), default="table")
@pass_context
def companies_list(ctx: Context, city: Optional[str], tier: Optional[int], limit: int, output_format: str):
    """列出所有目标公司"""
    import pandas as pd
    import json

    config = ctx.config
    companies_file = config.companies_file

    if not companies_file.exists():
        echo_error(f"公司列表文件不存在: {companies_file}")
        echo_info("请先导入公司数据: ai-job-apply companies import FILE")
        return

    df = pd.read_excel(companies_file)

    # 筛选
    if city:
        df = df[df["城市"].str.contains(city, na=False)]
        echo_info(f"筛选城市: {city}")

    if tier:
        if "优先级" in df.columns:
            df = df[df["优先级"] == tier]
            echo_info(f"筛选优先级: {tier}")
        else:
            echo_warning("公司列表中没有优先级列")

    total = len(df)
    df = df.head(limit)

    # 输出
    if output_format == "json":
        click.echo(json.dumps(df.to_dict(orient="records"), ensure_ascii=False, indent=2))
    elif output_format == "csv":
        click.echo(df.to_csv(index=False))
    else:
        # 表格输出
        click.echo(f"\n共 {total} 家公司 (显示前 {len(df)} 家)")
        click.echo("-" * 80)

        for idx, row in df.iterrows():
            name = row.get("公司名", "未知")
            city_val = row.get("城市", "")
            business = row.get("业务描述", "")[:30] + "..." if len(str(row.get("业务描述", ""))) > 30 else row.get("业务描述", "")
            email = row.get("招聘邮箱", "待查")

            click.echo(f"{idx + 1:3}. {click.style(name, fg='cyan', bold=True)}")
            click.echo(f"     城市: {city_val}  邮箱: {email}")
            click.echo(f"     业务: {business}")
            click.echo()


@cmd_companies.command("import")
@click.argument("file", type=click.Path(exists=True, path_type=Path))
@click.option("--append", "-a", is_flag=True, help="追加到现有列表（而非覆盖）")
@pass_context
def companies_import(ctx: Context, file: Path, append: bool):
    """从文件导入公司列表

    支持格式: Excel (.xlsx), CSV (.csv), TSV (.tsv), JSON (.json), Markdown表格 (.md)
    """
    import pandas as pd
    import json

    config = ctx.config
    output_file = config.companies_file

    echo_info(f"导入文件: {file}")
    echo_verbose(f"目标文件: {output_file}", ctx.verbose)

    # 根据文件类型读取
    suffix = file.suffix.lower()
    df = None

    try:
        if suffix == ".xlsx":
            df = pd.read_excel(file)
        elif suffix == ".csv":
            df = pd.read_csv(file)
        elif suffix == ".tsv":
            df = pd.read_csv(file, sep="\t")
        elif suffix == ".json":
            with open(file, "r", encoding="utf-8") as f:
                data = json.load(f)
            df = pd.DataFrame(data)
        elif suffix == ".md":
            # 解析 Markdown 表格
            content = file.read_text(encoding="utf-8")
            df = _parse_markdown_table(content)
        else:
            echo_error(f"不支持的文件格式: {suffix}")
            return
    except Exception as e:
        echo_error(f"读取文件失败: {e}")
        return

    if df is None or df.empty:
        echo_error("未能解析出有效数据")
        return

    # 确保必要列存在
    required_cols = ["公司名", "城市", "业务描述", "招聘邮箱"]
    for col in required_cols:
        if col not in df.columns:
            df[col] = ""

    # 追加或覆盖
    if append and output_file.exists():
        existing_df = pd.read_excel(output_file)
        df = pd.concat([existing_df, df], ignore_index=True)
        df = df.drop_duplicates(subset=["公司名"], keep="last")

    # 保存
    output_file.parent.mkdir(parents=True, exist_ok=True)
    df.to_excel(output_file, index=False)

    echo_success(f"已导入 {len(df)} 家公司到 {output_file}")


@cmd_companies.command("export")
@click.argument("file", type=click.Path(path_type=Path))
@click.option("--format", "-f", "output_format", type=click.Choice(["xlsx", "csv", "tsv", "json"]), default="xlsx")
@pass_context
def companies_export(ctx: Context, file: Path, output_format: str):
    """导出公司列表到文件"""
    import pandas as pd
    import json

    config = ctx.config
    companies_file = config.companies_file

    if not companies_file.exists():
        echo_error(f"公司列表文件不存在: {companies_file}")
        return

    df = pd.read_excel(companies_file)

    # 确保文件后缀正确
    if not file.suffix:
        file = file.with_suffix(f".{output_format}")

    if output_format == "xlsx":
        df.to_excel(file, index=False)
    elif output_format == "csv":
        df.to_csv(file, index=False, encoding="utf-8-sig")
    elif output_format == "tsv":
        df.to_csv(file, index=False, sep="\t", encoding="utf-8")
    elif output_format == "json":
        with open(file, "w", encoding="utf-8") as f:
            json.dump(df.to_dict(orient="records"), f, ensure_ascii=False, indent=2)

    echo_success(f"已导出 {len(df)} 家公司到 {file}")


@cmd_companies.command("search")
@click.argument("keyword")
@pass_context
def companies_search(ctx: Context, keyword: str):
    """搜索公司"""
    import pandas as pd

    config = ctx.config
    companies_file = config.companies_file

    if not companies_file.exists():
        echo_error(f"公司列表文件不存在: {companies_file}")
        return

    df = pd.read_excel(companies_file)

    # 在多个字段中搜索
    mask = (
        df["公司名"].str.contains(keyword, na=False, case=False) |
        df["业务描述"].str.contains(keyword, na=False, case=False) |
        df["城市"].str.contains(keyword, na=False, case=False)
    )
    results = df[mask]

    if results.empty:
        echo_warning(f"未找到匹配 '{keyword}' 的公司")
        return

    click.echo(f"\n找到 {len(results)} 家匹配的公司:")
    click.echo("-" * 60)

    for idx, row in results.iterrows():
        name = row.get("公司名", "未知")
        city = row.get("城市", "")
        business = row.get("业务描述", "")[:50]
        email = row.get("招聘邮箱", "")

        click.echo(f"\n  {click.style(name, fg='cyan', bold=True)} ({city})")
        click.echo(f"  业务: {business}")
        click.echo(f"  邮箱: {email}")


# =============================================================================
# email - 邮件管理命令组
# =============================================================================
@main.group("email")
def cmd_email():
    """邮件生成和发送"""
    pass


@cmd_email.group("template")
def email_template():
    """邮件模板管理"""
    pass


@email_template.command("show")
@pass_context
def template_show(ctx: Context):
    """显示当前邮件模板"""
    config = ctx.config
    template_dir = config.config_dir / "templates"
    template_file = template_dir / "email_template.md"

    if not template_file.exists():
        echo_warning("邮件模板不存在")
        echo_info(f"请创建模板文件: {template_file}")
        echo_info("或使用: ai-job-apply email template set FILE")
        return

    content = template_file.read_text(encoding="utf-8")
    click.echo(f"\n模板文件: {template_file}")
    click.echo("-" * 50)
    click.echo(content)


@email_template.command("set")
@click.argument("file", type=click.Path(exists=True, path_type=Path))
@pass_context
def template_set(ctx: Context, file: Path):
    """设置邮件模板"""
    config = ctx.config
    template_dir = config.config_dir / "templates"
    template_dir.mkdir(parents=True, exist_ok=True)
    template_file = template_dir / "email_template.md"

    content = file.read_text(encoding="utf-8")
    template_file.write_text(content, encoding="utf-8")

    echo_success(f"邮件模板已设置: {template_file}")


@cmd_email.command("generate")
@click.option("--company", "-c", help="只为指定公司生成")
@click.option("--force", "-f", is_flag=True, help="覆盖已有邮件")
@pass_context
def email_generate(ctx: Context, company: Optional[str], force: bool):
    """生成定制化求职邮件"""
    import pandas as pd
    import json
    import os
    from pathlib import Path as PathLib

    config = ctx.config
    companies_file = config.companies_file
    output_dir = config.output_dir / "generated_emails"

    if not companies_file.exists():
        echo_error(f"公司列表文件不存在: {companies_file}")
        return

    # 检查 API 配置
    api_key = config.openai_api_key
    if not api_key:
        echo_error("未配置 OpenAI API Key")
        echo_info("请设置: ai-job-apply config set openai.api_key YOUR_KEY")
        echo_info("或设置环境变量: OPENAI_API_KEY")
        return

    df = pd.read_excel(companies_file)

    if company:
        df = df[df["公司名"].str.contains(company, na=False)]
        if df.empty:
            echo_error(f"未找到公司: {company}")
            return

    echo_info(f"准备为 {len(df)} 家公司生成邮件")
    output_dir.mkdir(parents=True, exist_ok=True)

    # 尝试导入内容生成器
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key, base_url=config.openai_base_url)
    except ImportError:
        echo_error("请安装 openai 库: pip install openai")
        return

    # 加载简历模板
    resume_template = ""
    resume_file = config.config_dir / "templates" / "resume_template.md"
    if resume_file.exists():
        resume_template = resume_file.read_text(encoding="utf-8")

    with click.progressbar(df.iterrows(), length=len(df), label="生成邮件") as bar:
        for idx, row in bar:
            company_name = row["公司名"]
            company_dir = output_dir / company_name.replace("/", "_").replace("\\", "_")

            # 跳过已存在的
            if company_dir.exists() and not force:
                echo_verbose(f"跳过已存在: {company_name}", ctx.verbose)
                continue

            company_dir.mkdir(exist_ok=True)

            company_info = row.to_dict()

            try:
                # 分析公司
                analysis = _analyze_company(client, company_info, config)

                # 生成邮件
                email_content = _generate_email(client, company_info, analysis, config)

                # 生成定制简历
                if resume_template:
                    custom_resume = _generate_resume(client, company_info, analysis, resume_template, config)
                    (company_dir / "resume.md").write_text(custom_resume, encoding="utf-8")

                # 保存
                (company_dir / "email.txt").write_text(email_content, encoding="utf-8")
                (company_dir / "analysis.json").write_text(
                    json.dumps(analysis, ensure_ascii=False, indent=2),
                    encoding="utf-8"
                )
                (company_dir / "company_info.json").write_text(
                    json.dumps(company_info, ensure_ascii=False, indent=2, default=str),
                    encoding="utf-8"
                )

                echo_verbose(f"已生成: {company_name}", ctx.verbose)

            except Exception as e:
                echo_warning(f"生成失败 [{company_name}]: {e}")
                continue

    echo_success(f"邮件已生成到: {output_dir}")


@cmd_email.command("preview")
@click.argument("company")
@pass_context
def email_preview(ctx: Context, company: str):
    """预览为某公司生成的邮件"""
    config = ctx.config
    output_dir = config.output_dir / "generated_emails"

    # 查找公司目录
    company_dir = None
    for d in output_dir.iterdir():
        if d.is_dir() and company.lower() in d.name.lower():
            company_dir = d
            break

    if not company_dir:
        echo_error(f"未找到公司的生成内容: {company}")
        echo_info(f"请先生成: ai-job-apply email generate --company \"{company}\"")
        return

    email_file = company_dir / "email.txt"
    if not email_file.exists():
        echo_error(f"邮件文件不存在: {email_file}")
        return

    click.echo(f"\n公司: {click.style(company_dir.name, fg='cyan', bold=True)}")
    click.echo("=" * 60)
    click.echo(email_file.read_text(encoding="utf-8"))
    click.echo("=" * 60)

    # 显示分析结果
    analysis_file = company_dir / "analysis.json"
    if analysis_file.exists():
        import json
        analysis = json.loads(analysis_file.read_text(encoding="utf-8"))
        click.echo(f"\n匹配度: {click.style(analysis.get('匹配度', '未知'), fg='green')}")
        click.echo(f"切入角度: {analysis.get('切入角度', '')}")


@cmd_email.command("send")
@click.option("--company", "-c", help="只发送给指定公司")
@click.option("--dry-run", is_flag=True, help="模拟发送（不实际发送）")
@click.option("--batch", "-b", is_flag=True, help="批量发送（无需逐个确认）")
@pass_context
def email_send(ctx: Context, company: Optional[str], dry_run: bool, batch: bool):
    """发送求职邮件"""
    import json
    import smtplib
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart
    from email.mime.base import MIMEBase
    from email import encoders

    config = ctx.config
    output_dir = config.output_dir / "generated_emails"
    sent_log = config.output_dir / "sent_emails.txt"

    if not output_dir.exists():
        echo_error("没有已生成的邮件")
        echo_info("请先生成: ai-job-apply email generate")
        return

    # 检查邮箱配置
    if not dry_run:
        if not config.email_sender or not config.email_password:
            echo_error("未配置发件邮箱")
            echo_info("请设置: ai-job-apply config set email.sender YOUR_EMAIL")
            echo_info("请设置: ai-job-apply config set email.password YOUR_PASSWORD")
            return

    # 加载已发送记录
    sent_companies = set()
    if sent_log.exists():
        sent_companies = set(sent_log.read_text(encoding="utf-8").strip().split("\n"))

    # 获取待发送公司
    company_dirs = []
    for d in output_dir.iterdir():
        if not d.is_dir():
            continue
        if company and company.lower() not in d.name.lower():
            continue
        if d.name in sent_companies:
            echo_verbose(f"跳过已发送: {d.name}", ctx.verbose)
            continue
        company_dirs.append(d)

    if not company_dirs:
        echo_warning("没有待发送的邮件")
        return

    echo_info(f"准备发送 {len(company_dirs)} 封邮件")

    if dry_run:
        echo_warning("DRY RUN 模式 - 不会实际发送")

    sent_count = 0
    failed_count = 0

    for company_dir in company_dirs:
        company_name = company_dir.name
        email_file = company_dir / "email.txt"
        resume_file = company_dir / "resume.md"
        info_file = company_dir / "company_info.json"

        if not email_file.exists() or not info_file.exists():
            echo_warning(f"跳过 {company_name}: 文件不完整")
            continue

        # 读取公司信息
        company_info = json.loads(info_file.read_text(encoding="utf-8"))
        recipient = company_info.get("招聘邮箱", "")

        if not recipient or recipient == "待查" or "@" not in recipient:
            echo_warning(f"跳过 {company_name}: 无有效邮箱")
            continue

        # 解析邮件内容
        email_content = email_file.read_text(encoding="utf-8")
        subject, body = _parse_email_content(email_content)

        click.echo(f"\n{click.style(company_name, fg='cyan', bold=True)}")
        click.echo(f"  收件人: {recipient}")
        click.echo(f"  主题: {subject}")

        if dry_run:
            click.echo(click.style("  [DRY RUN] 模拟发送成功", fg="yellow"))
            sent_count += 1
            continue

        # 确认发送
        if not batch:
            if not click.confirm("  是否发送?"):
                echo_info("  已跳过")
                continue

        # 发送邮件
        try:
            _send_email(
                config=config,
                recipient=recipient,
                subject=subject,
                body=body,
                resume_path=resume_file if resume_file.exists() else None,
                company_name=company_name
            )

            # 记录已发送
            with open(sent_log, "a", encoding="utf-8") as f:
                f.write(f"{company_name}\n")

            echo_success(f"  已发送到 {recipient}")
            sent_count += 1

        except Exception as e:
            echo_error(f"  发送失败: {e}")
            failed_count += 1

    click.echo()
    echo_info(f"发送完成: 成功 {sent_count}, 失败 {failed_count}")


def _parse_email_content(content: str):
    """解析邮件文件获取主题和正文"""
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

    return subject, "\n".join(body_lines).strip()


def _send_email(config, recipient: str, subject: str, body: str, resume_path, company_name: str):
    """发送邮件"""
    import smtplib
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart
    from email.mime.base import MIMEBase
    from email import encoders

    msg = MIMEMultipart()
    msg["From"] = config.email_sender
    msg["To"] = recipient
    msg["Subject"] = subject

    msg.attach(MIMEText(body, "plain", "utf-8"))

    # 附加简历
    if resume_path and resume_path.exists():
        with open(resume_path, "rb") as f:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(f.read())
            encoders.encode_base64(part)
            filename = f"简历_{company_name}.md"
            part.add_header("Content-Disposition", f'attachment; filename="{filename}"')
            msg.attach(part)

    with smtplib.SMTP(config.smtp_server, config.smtp_port) as server:
        server.starttls()
        server.login(config.email_sender, config.email_password)
        server.send_message(msg)


def _analyze_company(client, company_info: dict, config) -> dict:
    """使用 AI 分析公司"""
    import json

    prompt = f"""你是一个资深的求职顾问。请分析以下公司信息并给出投递建议：

公司名：{company_info.get('公司名', '')}
官网：{company_info.get('官网', '无')}
城市：{company_info.get('城市', '')}
业务描述：{company_info.get('业务描述', '')}
融资阶段：{company_info.get('融资阶段', '无')}
特殊要求：{company_info.get('特殊要求', '无')}

请输出以下内容（JSON格式）：
{{
    "匹配度": "高/中/低",
    "匹配原因": "为什么这个候选人适合这家公司",
    "突出重点": ["应该在邮件/简历中强调的3-5个点"],
    "切入角度": "最佳的沟通切入点"
}}"""

    response = client.chat.completions.create(
        model=config.get("openai", "model", default="gpt-4o-mini"),
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"}
    )
    return json.loads(response.choices[0].message.content)


def _generate_email(client, company_info: dict, analysis: dict, config) -> str:
    """使用 AI 生成邮件"""
    user_name = config.get("user", "name", default="")

    prompt = f"""你是一个求职信撰写专家。请写一封个性化的求职邮件：

收件人：{company_info.get('公司名', '')} 招聘团队
目标职位：AI Agent开发工程师

公司信息：
- 业务：{company_info.get('业务描述', '')}
- 城市：{company_info.get('城市', '')}
- 融资：{company_info.get('融资阶段', '无')}

切入角度：{analysis.get('切入角度', '')}
匹配原因：{analysis.get('匹配原因', '')}

要求：
1. 邮件标题简洁专业
2. 正文3-4段，不超过300字
3. 语气真诚专业，不卑不亢

输出格式：
主题：[邮件主题]
---
[邮件正文]"""

    response = client.chat.completions.create(
        model=config.get("openai", "model_advanced", default="gpt-4o"),
        messages=[{"role": "user", "content": prompt}]
    )
    return response.choices[0].message.content


def _generate_resume(client, company_info: dict, analysis: dict, template: str, config) -> str:
    """使用 AI 生成定制简历"""
    prompt = f"""你是一个简历优化专家。请根据以下信息，对简历进行定制化调整：

原始简历：
{template}

目标公司：{company_info.get('公司名', '')}
业务方向：{company_info.get('业务描述', '')}
应该突出的重点：{analysis.get('突出重点', [])}
匹配原因：{analysis.get('匹配原因', '')}

要求：
1. 保持简历真实性，不编造经历
2. 调整项目描述的重点和顺序
3. 保持简历简洁(1-2页)
4. 使用Markdown格式输出

请输出定制化的简历全文。"""

    response = client.chat.completions.create(
        model=config.get("openai", "model_advanced", default="gpt-4o"),
        messages=[{"role": "user", "content": prompt}]
    )
    return response.choices[0].message.content


# =============================================================================
# track - 投递追踪命令组
# =============================================================================
@main.group("track")
def cmd_track():
    """投递效果追踪"""
    pass


@cmd_track.command("status")
@pass_context
def track_status(ctx: Context):
    """查看投递状态统计"""
    import pandas as pd

    config = ctx.config
    tracking_file = config.tracking_file

    if not tracking_file.exists():
        echo_warning("追踪文件不存在，正在初始化...")
        _init_tracking_file(tracking_file)

    df = pd.read_excel(tracking_file)

    total = len(df)
    if total == 0:
        echo_warning("暂无投递记录")
        return

    # 统计
    replied = len(df[df["是否回复"] == "是"])
    interviews = len(df[df["面试邀请"] == "是"])

    click.echo()
    click.echo(click.style("=" * 50, fg="blue"))
    click.echo(click.style("        投递统计报告", fg="blue", bold=True))
    click.echo(click.style("=" * 50, fg="blue"))

    click.echo(f"\n总投递数:    {click.style(str(total), fg='cyan', bold=True)}")
    click.echo(f"已回复:      {click.style(str(replied), fg='green')} ({replied/total*100:.1f}%)")
    click.echo(f"面试邀请:    {click.style(str(interviews), fg='green')} ({interviews/total*100:.1f}%)")

    click.echo(f"\n{click.style('按城市分布:', bold=True)}")
    city_counts = df["城市"].value_counts()
    for city, count in city_counts.head(10).items():
        bar = "█" * int(count / total * 20)
        click.echo(f"  {city:10s} {bar} {count}")

    click.echo(f"\n{click.style('按投递渠道:', bold=True)}")
    if "投递渠道" in df.columns:
        channel_counts = df["投递渠道"].value_counts()
        for channel, count in channel_counts.items():
            click.echo(f"  {channel}: {count}")


@cmd_track.command("update")
@click.argument("company")
@click.option("--replied", "-r", is_flag=True, help="标记为已回复")
@click.option("--interview", "-i", is_flag=True, help="标记为收到面试邀请")
@click.option("--result", "-R", help="最终结果")
@click.option("--notes", "-n", help="备注")
@pass_context
def track_update(ctx: Context, company: str, replied: bool, interview: bool, result: Optional[str], notes: Optional[str]):
    """更新某公司的投递状态

    示例:
        ai-job-apply track update "公司名" --replied
        ai-job-apply track update "公司名" --interview --notes "二面"
    """
    import pandas as pd
    from datetime import datetime

    config = ctx.config
    tracking_file = config.tracking_file

    if not tracking_file.exists():
        echo_error("追踪文件不存在")
        return

    df = pd.read_excel(tracking_file)

    # 查找公司
    mask = df["公司名"].str.contains(company, na=False, case=False)
    if not mask.any():
        echo_error(f"未找到公司: {company}")
        return

    idx = df[mask].index[0]
    company_name = df.loc[idx, "公司名"]

    if replied:
        df.loc[idx, "是否回复"] = "是"
        df.loc[idx, "回复日期"] = datetime.now().strftime("%Y-%m-%d")

    if interview:
        df.loc[idx, "面试邀请"] = "是"
        df.loc[idx, "面试日期"] = datetime.now().strftime("%Y-%m-%d")

    if result:
        df.loc[idx, "最终结果"] = result

    if notes:
        df.loc[idx, "备注"] = notes

    df.to_excel(tracking_file, index=False)
    echo_success(f"已更新: {company_name}")


@cmd_track.command("export")
@click.option("--output", "-o", type=click.Path(path_type=Path), help="输出文件路径")
@pass_context
def track_export(ctx: Context, output: Optional[Path]):
    """导出追踪报告"""
    import pandas as pd
    from datetime import datetime

    config = ctx.config
    tracking_file = config.tracking_file

    if not tracking_file.exists():
        echo_error("追踪文件不存在")
        return

    if not output:
        output = Path(f"投递追踪报告_{datetime.now().strftime('%Y%m%d')}.xlsx")

    df = pd.read_excel(tracking_file)
    df.to_excel(output, index=False)

    echo_success(f"报告已导出: {output}")


def _init_tracking_file(tracking_file: Path):
    """初始化追踪文件"""
    import pandas as pd

    df = pd.DataFrame(columns=[
        "公司名", "城市", "业务描述", "投递日期", "投递渠道",
        "是否回复", "回复日期", "面试邀请", "面试日期",
        "最终结果", "备注", "匹配度", "招聘邮箱"
    ])
    tracking_file.parent.mkdir(parents=True, exist_ok=True)
    df.to_excel(tracking_file, index=False)


# =============================================================================
# boss - Boss直聘命令组
# =============================================================================
@main.group("boss")
def cmd_boss():
    """Boss直聘自动投递"""
    pass


@cmd_boss.command("login")
@pass_context
def boss_login(ctx: Context):
    """登录 Boss直聘（扫码登录）"""
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
    except ImportError:
        echo_error("请安装 selenium: pip install selenium")
        return

    echo_info("启动浏览器...")

    chrome_options = Options()
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])

    driver = webdriver.Chrome(options=chrome_options)
    driver.get("https://www.zhipin.com/web/user/")

    echo_info("请在浏览器中扫码登录...")
    click.pause("登录完成后按任意键继续...")

    # 保存 cookies
    import json
    config = ctx.config
    cookies_file = config.config_dir / "boss_cookies.json"

    cookies = driver.get_cookies()
    cookies_file.write_text(json.dumps(cookies, ensure_ascii=False, indent=2))

    echo_success(f"登录成功，cookies 已保存: {cookies_file}")
    driver.quit()


@cmd_boss.command("search")
@click.argument("keyword")
@click.option("--city", "-c", default="101010100", help="城市代码 (默认北京)")
@click.option("--limit", "-n", type=int, default=20, help="显示数量限制")
@pass_context
def boss_search(ctx: Context, keyword: str, city: str, limit: int):
    """搜索 Boss直聘职位

    城市代码: 北京=101010100, 上海=101020100, 深圳=101280600, 杭州=101210100
    """
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
    except ImportError:
        echo_error("请安装 selenium: pip install selenium")
        return

    import json
    import time

    config = ctx.config
    cookies_file = config.config_dir / "boss_cookies.json"

    echo_info(f"搜索: {keyword} (城市: {city})")

    chrome_options = Options()
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])

    driver = webdriver.Chrome(options=chrome_options)

    try:
        # 加载 cookies
        driver.get("https://www.zhipin.com")
        time.sleep(1)

        if cookies_file.exists():
            cookies = json.loads(cookies_file.read_text())
            for cookie in cookies:
                try:
                    driver.add_cookie(cookie)
                except Exception:
                    pass

        # 搜索
        url = f"https://www.zhipin.com/web/geek/job?query={keyword}&city={city}"
        driver.get(url)
        time.sleep(2)

        # 提取职位
        jobs = []
        try:
            job_cards = driver.find_elements(By.CSS_SELECTOR, ".job-card-wrapper")

            for card in job_cards[:limit]:
                try:
                    job_name = card.find_element(By.CSS_SELECTOR, ".job-name").text
                    company_name = card.find_element(By.CSS_SELECTOR, ".company-name").text
                    salary = card.find_element(By.CSS_SELECTOR, ".salary").text
                    job_link = card.find_element(By.CSS_SELECTOR, ".job-card-left").get_attribute("href")

                    jobs.append({
                        "job_name": job_name,
                        "company_name": company_name,
                        "salary": salary,
                        "link": job_link
                    })
                except Exception:
                    continue
        except Exception as e:
            echo_error(f"提取职位失败: {e}")

        if not jobs:
            echo_warning("未找到职位")
            return

        click.echo(f"\n找到 {len(jobs)} 个职位:")
        click.echo("-" * 60)

        for i, job in enumerate(jobs, 1):
            click.echo(f"\n{i}. {click.style(job['job_name'], fg='cyan', bold=True)}")
            click.echo(f"   公司: {job['company_name']}")
            click.echo(f"   薪资: {click.style(job['salary'], fg='green')}")
            click.echo(f"   链接: {job['link']}")

    finally:
        driver.quit()


@cmd_boss.command("apply")
@click.option("--keyword", "-k", default="AI Agent", help="搜索关键词")
@click.option("--city", "-c", multiple=True, default=["101010100"], help="城市代码（可多个）")
@click.option("--max", "-m", "max_jobs", type=int, default=30, help="最多投递数量")
@click.option("--greeting", "-g", type=click.Path(exists=True, path_type=Path), help="打招呼模板文件")
@pass_context
def boss_apply(ctx: Context, keyword: str, city: tuple, max_jobs: int, greeting: Optional[Path]):
    """自动投递 Boss直聘职位

    示例:
        ai-job-apply boss apply --keyword "AI Agent" --max 20
        ai-job-apply boss apply -k "Python" -c 101010100 -c 101020100 -m 50
    """
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        from selenium.common.exceptions import TimeoutException, NoSuchElementException
    except ImportError:
        echo_error("请安装 selenium: pip install selenium")
        return

    import json
    import time

    config = ctx.config
    cookies_file = config.config_dir / "boss_cookies.json"
    applied_file = config.output_dir / "boss_applied.json"

    # 加载打招呼模板
    greeting_template = None
    if greeting:
        greeting_template = greeting.read_text(encoding="utf-8")
    else:
        greeting_template = """您好，我对贵公司的{job_name}岗位非常感兴趣。

期待能进一步交流！"""

    # 加载已投递记录
    applied_jobs = set()
    if applied_file.exists():
        applied_jobs = set(json.loads(applied_file.read_text()))

    echo_info(f"关键词: {keyword}")
    echo_info(f"城市: {', '.join(city)}")
    echo_info(f"最多投递: {max_jobs}")
    echo_info(f"已投递: {len(applied_jobs)}")

    if not click.confirm("\n开始自动投递?"):
        echo_info("已取消")
        return

    chrome_options = Options()
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option("useAutomationExtension", False)

    driver = webdriver.Chrome(options=chrome_options)
    wait = WebDriverWait(driver, 10)

    try:
        # 加载 cookies 或登录
        driver.get("https://www.zhipin.com")
        time.sleep(1)

        if cookies_file.exists():
            cookies = json.loads(cookies_file.read_text())
            for cookie in cookies:
                try:
                    driver.add_cookie(cookie)
                except Exception:
                    pass
            driver.refresh()
            time.sleep(1)
        else:
            driver.get("https://www.zhipin.com/web/user/")
            echo_info("请扫码登录...")
            click.pause("登录完成后按任意键继续...")

            # 保存 cookies
            cookies = driver.get_cookies()
            applied_file.parent.mkdir(parents=True, exist_ok=True)
            cookies_file.write_text(json.dumps(cookies, ensure_ascii=False, indent=2))

        applied_count = 0

        for city_code in city:
            if applied_count >= max_jobs:
                break

            echo_info(f"\n搜索城市: {city_code}")
            url = f"https://www.zhipin.com/web/geek/job?query={keyword}&city={city_code}"
            driver.get(url)
            time.sleep(2)

            page = 1
            while applied_count < max_jobs:
                click.echo(f"\n--- 第 {page} 页 ---")

                # 获取职位列表
                try:
                    job_cards = driver.find_elements(By.CSS_SELECTOR, ".job-card-wrapper")
                except Exception:
                    job_cards = []

                if not job_cards:
                    echo_warning("没有更多职位")
                    break

                for card in job_cards:
                    if applied_count >= max_jobs:
                        break

                    try:
                        job_name = card.find_element(By.CSS_SELECTOR, ".job-name").text
                        company_name = card.find_element(By.CSS_SELECTOR, ".company-name").text
                        job_link = card.find_element(By.CSS_SELECTOR, ".job-card-left").get_attribute("href")

                        if job_link in applied_jobs:
                            echo_verbose(f"跳过已投递: {company_name}", ctx.verbose)
                            continue

                        click.echo(f"\n[{applied_count + 1}/{max_jobs}] {click.style(company_name, fg='cyan')} - {job_name}")

                        # 访问职位详情
                        driver.get(job_link)
                        time.sleep(1)

                        # 点击沟通按钮
                        try:
                            chat_btn = wait.until(
                                EC.element_to_be_clickable((By.CSS_SELECTOR, ".btn-startchat"))
                            )
                            chat_btn.click()
                            time.sleep(1)

                            # 发送打招呼
                            if greeting_template:
                                try:
                                    greeting_msg = greeting_template.format(
                                        job_name=job_name,
                                        company_name=company_name
                                    )
                                    input_box = driver.find_element(By.CSS_SELECTOR, ".chat-input textarea")
                                    input_box.send_keys(greeting_msg)
                                    time.sleep(0.5)

                                    send_btn = driver.find_element(By.CSS_SELECTOR, ".btn-send")
                                    send_btn.click()
                                    time.sleep(1)
                                except Exception:
                                    pass

                            # 记录已投递
                            applied_jobs.add(job_link)
                            applied_file.write_text(json.dumps(list(applied_jobs), indent=2))

                            applied_count += 1
                            echo_success(f"  投递成功 ({applied_count}/{max_jobs})")

                        except TimeoutException:
                            echo_warning(f"  沟通按钮不可用")
                        except Exception as e:
                            echo_warning(f"  投递失败: {e}")

                        time.sleep(2)  # 避免频率过高

                    except Exception as e:
                        echo_verbose(f"处理职位失败: {e}", ctx.verbose)
                        continue

                # 下一页
                try:
                    next_btn = driver.find_element(By.CSS_SELECTOR, ".ui-icon-arrow-right")
                    next_btn.click()
                    time.sleep(2)
                    page += 1
                except NoSuchElementException:
                    echo_info("没有更多页面")
                    break

        click.echo()
        echo_success(f"投递完成: 共投递 {applied_count} 个职位")

    except KeyboardInterrupt:
        echo_warning("\n用户中断")
    finally:
        driver.quit()


# =============================================================================
# 辅助函数
# =============================================================================
def _parse_markdown_table(content: str):
    """解析 Markdown 表格"""
    import pandas as pd

    lines = content.strip().split("\n")
    data = []
    headers = None

    for line in lines:
        if "|" not in line:
            continue
        if "---" in line:
            continue

        parts = [p.strip() for p in line.split("|")]
        parts = [p for p in parts if p]

        if headers is None:
            headers = parts
        else:
            if len(parts) == len(headers):
                data.append(dict(zip(headers, parts)))

    return pd.DataFrame(data) if data else pd.DataFrame()


if __name__ == "__main__":
    main()
