"""
内容生成模块 - 使用AI生成定制化简历和邮件
"""
import json
import time
from pathlib import Path
from typing import Dict, Any, Optional

from openai import OpenAI

from ai_job_apply.core.config import get_config
from ai_job_apply.utils.helpers import ensure_dir, sanitize_filename


class ContentGenerator:
    """AI内容生成器"""

    def __init__(self):
        config = get_config()
        self.client = OpenAI(
            api_key=config.openai_api_key,
            base_url=config.openai_base_url,
        )
        self.model = config.get("openai", "model", default="gpt-4o-mini")
        self.model_advanced = config.get("openai", "model_advanced", default="gpt-4o")
        self.output_dir = config.output_dir / "generated_emails"
        self.resume_template = self._load_resume_template()

    def _load_resume_template(self) -> str:
        """加载简历模板"""
        config = get_config()
        template_file = config.resume_template_file

        if template_file.exists():
            return template_file.read_text(encoding="utf-8")

        # 如果配置目录没有，尝试当前目录
        local_template = Path("resume_template.md")
        if local_template.exists():
            return local_template.read_text(encoding="utf-8")

        return ""

    def set_resume_template(self, template: str):
        """设置简历模板"""
        self.resume_template = template

    def analyze_company(self, company_info: Dict[str, Any]) -> Dict[str, Any]:
        """分析公司并给出投递建议"""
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
    "切入角度": "最佳的沟通切入点（如最近融资、技术栈、业务方向等）"
}}"""

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
        )
        return json.loads(response.choices[0].message.content)

    def generate_custom_resume(self, company_info: Dict[str, Any], analysis: Dict[str, Any]) -> str:
        """生成定制化简历"""
        if not self.resume_template:
            raise ValueError("简历模板未设置，请先配置 resume_template")

        prompt = f"""你是一个简历优化专家。请根据以下信息，对简历进行定制化调整：

原始简历：
{self.resume_template}

目标公司：{company_info.get('公司名', '')}
业务方向：{company_info.get('业务描述', '')}
应该突出的重点：{analysis.get('突出重点', [])}
匹配原因：{analysis.get('匹配原因', '')}

要求：
1. 保持简历真实性，不编造经历
2. 调整项目描述的重点和顺序，突出与公司业务相关的部分
3. 在自我评价中体现对该公司业务的理解和兴趣
4. 保持简历简洁(1-2页)
5. 使用Markdown格式输出

请输出定制化的简历全文。"""

        response = self.client.chat.completions.create(
            model=self.model_advanced,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.choices[0].message.content

    def generate_email(
        self, company_info: Dict[str, Any], analysis: Dict[str, Any], user_info: Optional[Dict[str, Any]] = None
    ) -> str:
        """生成个性化求职邮件"""
        config = get_config()
        if user_info is None:
            user_info = config.get("user", default={})

        # 构建候选人背景描述
        candidate_bg = f"""- 姓名：{user_info.get('name', '候选人')}
- 电话：{user_info.get('phone', '')}
- 邮箱：{user_info.get('email', '')}"""

        prompt = f"""你是一个求职信撰写专家。请写一封个性化的求职邮件：

收件人：{company_info.get('公司名', '')} 招聘团队
目标职位：AI Agent开发工程师/实习生
候选人背景：
{candidate_bg}

公司信息：
- 业务：{company_info.get('业务描述', '')}
- 城市：{company_info.get('城市', '')}
- 融资：{company_info.get('融资阶段', '无')}

切入角度：{analysis.get('切入角度', '')}
匹配原因：{analysis.get('匹配原因', '')}

要求：
1. 邮件标题简洁专业
2. 正文3-4段，不超过300字
3. 第一段：表达对公司业务的了解和兴趣
4. 第二段：简要说明核心竞争力
5. 第三段：说明为什么适合这家公司
6. 结尾：表达期待，提供联系方式
7. 语气真诚专业，不卑不亢

输出格式：
主题：[邮件主题]
---
[邮件正文]"""

        response = self.client.chat.completions.create(
            model=self.model_advanced,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.choices[0].message.content

    def process_company(self, company_info: Dict[str, Any], skip_low_match: bool = True) -> Optional[Path]:
        """处理单个公司，生成所有内容"""
        company_name = company_info.get("公司名", "unknown")
        safe_name = sanitize_filename(company_name)

        # 分析公司
        analysis = self.analyze_company(company_info)

        if skip_low_match and analysis.get("匹配度") == "低":
            return None

        # 生成内容
        custom_resume = self.generate_custom_resume(company_info, analysis)
        email_content = self.generate_email(company_info, analysis)

        # 保存文件
        company_dir = ensure_dir(self.output_dir / safe_name)

        (company_dir / "resume.md").write_text(custom_resume, encoding="utf-8")
        (company_dir / "email.txt").write_text(email_content, encoding="utf-8")
        (company_dir / "analysis.json").write_text(json.dumps(analysis, ensure_ascii=False, indent=2), encoding="utf-8")
        (company_dir / "company_info.json").write_text(
            json.dumps(company_info, ensure_ascii=False, indent=2), encoding="utf-8"
        )

        return company_dir

    def batch_generate(
        self, companies: list, skip_low_match: bool = True, rate_limit_delay: float = 1.0, callback=None
    ) -> Dict[str, Any]:
        """批量生成内容"""
        results = {"success": [], "skipped": [], "failed": []}

        for i, company in enumerate(companies):
            company_name = company.get("公司名", "unknown")

            try:
                if callback:
                    callback(f"[{i + 1}/{len(companies)}] 处理: {company_name}")

                result = self.process_company(company, skip_low_match)

                if result:
                    results["success"].append(company_name)
                else:
                    results["skipped"].append(company_name)

                time.sleep(rate_limit_delay)

            except Exception as e:
                results["failed"].append({"company": company_name, "error": str(e)})

        return results
