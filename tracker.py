import pandas as pd
from pathlib import Path
import json
from datetime import datetime
from typing import Dict, List


class ApplicationTracker:
    """投递效果追踪分析"""

    def __init__(self):
        self.output_dir = Path("generated_emails")
        self.tracking_file = Path("application_tracking.xlsx")

    def initialize_tracking(self):
        """Initialize tracking spreadsheet"""
        if self.tracking_file.exists():
            return pd.read_excel(self.tracking_file)

        # Create initial tracking sheet
        df = pd.DataFrame(columns=[
            '公司名', '城市', '业务描述', '投递日期', '投递渠道',
            '是否回复', '回复日期', '面试邀请', '面试日期',
            '最终结果', '备注', '匹配度', '招聘邮箱'
        ])
        df.to_excel(self.tracking_file, index=False)
        return df

    def import_generated_applications(self):
        """Import all generated applications to tracking sheet"""
        df = self.initialize_tracking()

        for company_dir in self.output_dir.iterdir():
            if not company_dir.is_dir():
                continue

            company_name = company_dir.name

            # Skip if already in tracking
            if company_name in df['公司名'].values:
                continue

            # Load company info and analysis
            info_file = company_dir / "company_info.json"
            analysis_file = company_dir / "analysis.json"

            if not info_file.exists():
                continue

            info = json.loads(info_file.read_text(encoding='utf-8'))
            analysis = json.loads(analysis_file.read_text(encoding='utf-8')) if analysis_file.exists() else {}

            # Add to dataframe
            new_row = {
                '公司名': company_name,
                '城市': info.get('城市', ''),
                '业务描述': info.get('业务描述', ''),
                '投递日期': datetime.now().strftime('%Y-%m-%d'),
                '投递渠道': '邮件',
                '是否回复': '否',
                '回复日期': '',
                '面试邀请': '否',
                '面试日期': '',
                '最终结果': '待定',
                '备注': '',
                '匹配度': analysis.get('匹配度', ''),
                '招聘邮箱': info.get('招聘邮箱', '')
            }

            df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)

        # Save
        df.to_excel(self.tracking_file, index=False)
        print(f"✓ Tracking sheet updated: {len(df)} companies")
        return df

    def generate_statistics(self):
        """Generate application statistics"""
        df = pd.read_excel(self.tracking_file)

        print("\n=== 投递统计 ===\n")

        print(f"总投递数: {len(df)}")
        print(f"已回复: {len(df[df['是否回复'] == '是'])}")
        print(f"面试邀请: {len(df[df['面试邀请'] == '是'])}")

        print("\n按城市统计:")
        print(df['城市'].value_counts())

        print("\n按匹配度统计:")
        print(df['匹配度'].value_counts())

        print("\n按投递渠道统计:")
        print(df['投递渠道'].value_counts())

        # Response rate
        replied = len(df[df['是否回复'] == '是'])
        total = len(df)
        if total > 0:
            print(f"\n回复率: {replied / total * 100:.1f}%")

        # Interview rate
        interviews = len(df[df['面试邀请'] == '是'])
        if total > 0:
            print(f"面试率: {interviews / total * 100:.1f}%")

    def export_pending_companies(self) -> List[str]:
        """Export companies that haven't been applied yet"""
        df = pd.read_excel(self.tracking_file)
        pending = df[df['投递日期'].isna() | (df['投递日期'] == '')]
        return pending['公司名'].tolist()

    def mark_as_sent(self, company_name: str, channel: str = '邮件'):
        """Mark a company as applied"""
        df = pd.read_excel(self.tracking_file)

        idx = df[df['公司名'] == company_name].index
        if len(idx) > 0:
            df.loc[idx[0], '投递日期'] = datetime.now().strftime('%Y-%m-%d')
            df.loc[idx[0], '投递渠道'] = channel
            df.to_excel(self.tracking_file, index=False)
            print(f"✓ Marked {company_name} as sent via {channel}")

    def update_response(
        self,
        company_name: str,
        replied: bool = False,
        interview: bool = False,
        notes: str = ""
    ):
        """Update application response status"""
        df = pd.read_excel(self.tracking_file)

        idx = df[df['公司名'] == company_name].index
        if len(idx) > 0:
            if replied:
                df.loc[idx[0], '是否回复'] = '是'
                df.loc[idx[0], '回复日期'] = datetime.now().strftime('%Y-%m-%d')
            if interview:
                df.loc[idx[0], '面试邀请'] = '是'
            if notes:
                df.loc[idx[0], '备注'] = notes

            df.to_excel(self.tracking_file, index=False)
            print(f"✓ Updated {company_name}")


if __name__ == "__main__":
    tracker = ApplicationTracker()

    # Import generated applications
    tracker.import_generated_applications()

    # Show statistics
    tracker.generate_statistics()
