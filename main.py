import os
import json
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI
from typing import Dict, List
import time

load_dotenv()

class AIRecruitmentAgent:
    def __init__(self):
        self.client = OpenAI(
            api_key=os.getenv("OPENAI_API_KEY"),
            base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
        )
        self.resume_template = Path("resume_template.md").read_text(encoding='utf-8')
        self.companies_file = "target_companies.xlsx"
        self.output_dir = Path("generated_emails")
        self.output_dir.mkdir(exist_ok=True)

    def load_companies(self) -> pd.DataFrame:
        """Load target companies from Excel"""
        if not Path(self.companies_file).exists():
            # Create sample template
            df = pd.DataFrame({
                '公司名': ['示例公司'],
                '官网': ['https://example.com'],
                '招聘邮箱': ['hr@example.com'],
                '城市': ['北京'],
                '业务描述': ['AI Agent平台'],
                '融资阶段': ['A轮'],
                '特殊要求': ['']
            })
            df.to_excel(self.companies_file, index=False)
            print(f"Created template file: {self.companies_file}")
            return df
        return pd.read_excel(self.companies_file)

    def analyze_company(self, company_info: Dict) -> str:
        """Use GPT to analyze company and customize approach"""
        prompt = f"""你是一个资深的求职顾问。请分析以下公司信息并给出投递建议：

公司名：{company_info['公司名']}
官网：{company_info.get('官网', '无')}
城市：{company_info['城市']}
业务描述：{company_info['业务描述']}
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
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"}
        )
        return json.loads(response.choices[0].message.content)

    def generate_custom_resume(self, company_info: Dict, analysis: Dict) -> str:
        """Generate customized resume based on company analysis"""
        prompt = f"""你是一个简历优化专家。请根据以下信息，对简历进行定制化调整：

原始简历：
{self.resume_template}

目标公司：{company_info['公司名']}
业务方向：{company_info['业务描述']}
应该突出的重点：{analysis['突出重点']}
匹配原因：{analysis['匹配原因']}

要求：
1. 保持简历真实性，不编造经历
2. 调整项目描述的重点和顺序，突出与公司业务相关的部分
3. 在自我评价中体现对该公司业务的理解和兴趣
4. 保持简历简洁(1-2页)
5. 使用Markdown格式输出

请输出定制化的简历全文。"""

        response = self.client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}]
        )
        return response.choices[0].message.content

    def generate_email(self, company_info: Dict, analysis: Dict) -> str:
        """Generate personalized application email"""
        prompt = f"""你是一个求职信撰写专家。请写一封个性化的求职邮件：

收件人：{company_info['公司名']} 招聘团队
目标职位：AI Agent开发工程师/实习生
候选人背景：
- 21岁，信阳学院AI专业
- 科大讯飞实习 + 云梦智联AI Agent工程师(在职)
- 中国软件杯国家一等奖(队长)、iFLYTEK AI开发者大赛全国亚军
- 《AI智能体核心技术剖析与实践》清华大学出版社核心编者
- 精通LangChain、LangGraph、CrewAI、RAG等技术

公司信息：
- 业务：{company_info['业务描述']}
- 城市：{company_info['城市']}
- 融资：{company_info.get('融资阶段', '无')}

切入角度：{analysis['切入角度']}
匹配原因：{analysis['匹配原因']}

要求：
1. 邮件标题简洁专业
2. 正文3-4段，不超过300字
3. 第一段：表达对公司业务的了解和兴趣
4. 第二段：简要说明核心竞争力(奖项+经验+技术)
5. 第三段：说明为什么适合这家公司
6. 结尾：表达期待，提供联系方式
7. 语气真诚专业，不卑不亢

输出格式：
主题：[邮件主题]
---
[邮件正文]"""

        response = self.client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}]
        )
        return response.choices[0].message.content

    def process_company(self, company_info: Dict, index: int):
        """Process single company application"""
        company_name = company_info['公司名']
        print(f"\n[{index}] Processing: {company_name}")

        # Step 1: Analyze company
        print("  - Analyzing company match...")
        analysis = self.analyze_company(company_info)
        print(f"  - Match level: {analysis['匹配度']}")

        if analysis['匹配度'] == '低':
            print(f"  - Skipped (low match)")
            return

        # Step 2: Generate customized resume
        print("  - Generating customized resume...")
        custom_resume = self.generate_custom_resume(company_info, analysis)

        # Step 3: Generate email
        print("  - Generating application email...")
        email_content = self.generate_email(company_info, analysis)

        # Step 4: Save outputs
        company_dir = self.output_dir / company_name.replace('/', '_')
        company_dir.mkdir(exist_ok=True)

        # Save resume
        (company_dir / "resume.md").write_text(custom_resume, encoding='utf-8')

        # Save email
        (company_dir / "email.txt").write_text(email_content, encoding='utf-8')

        # Save analysis
        (company_dir / "analysis.json").write_text(
            json.dumps(analysis, ensure_ascii=False, indent=2),
            encoding='utf-8'
        )

        # Save company info for reference
        (company_dir / "company_info.json").write_text(
            json.dumps(company_info, ensure_ascii=False, indent=2),
            encoding='utf-8'
        )

        print(f"  ✓ Completed: {company_dir}")
        time.sleep(1)  # Rate limiting

    def run(self):
        """Main execution"""
        print("=== AI Recruitment Agent Started ===\n")

        # Load companies
        df = self.load_companies()
        print(f"Loaded {len(df)} companies\n")

        # Process each company
        for idx, row in df.iterrows():
            try:
                self.process_company(row.to_dict(), idx + 1)
            except Exception as e:
                print(f"  ✗ Error processing {row['公司名']}: {e}")
                continue

        print("\n=== All Done! ===")
        print(f"Output directory: {self.output_dir.absolute()}")


if __name__ == "__main__":
    agent = AIRecruitmentAgent()
    agent.run()
