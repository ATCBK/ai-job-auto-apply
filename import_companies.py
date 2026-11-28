import pandas as pd
import json
from pathlib import Path
import re


class CompanyDataImporter:
    """从多种格式导入公司数据到Excel"""

    def __init__(self):
        self.output_file = "target_companies.xlsx"

    def parse_csv_text(self, text: str) -> pd.DataFrame:
        """Parse CSV format from agent output"""
        lines = text.strip().split('\n')
        data = []

        for line in lines:
            if not line.strip() or line.startswith('#'):
                continue

            # Try comma-separated
            if ',' in line:
                parts = [p.strip() for p in line.split(',')]
            # Try pipe-separated
            elif '|' in line:
                parts = [p.strip() for p in line.split('|')]
            else:
                continue

            if len(parts) >= 4:  # At least: name, website, email, city
                data.append({
                    '公司名': parts[0],
                    '官网': parts[1] if len(parts) > 1 else '',
                    '招聘邮箱': parts[2] if len(parts) > 2 else '待查',
                    '城市': parts[3] if len(parts) > 3 else '',
                    '业务描述': parts[4] if len(parts) > 4 else '',
                    '融资阶段': parts[5] if len(parts) > 5 else '',
                    '特殊要求': parts[6] if len(parts) > 6 else ''
                })

        return pd.DataFrame(data)

    def parse_markdown_table(self, text: str) -> pd.DataFrame:
        """Parse markdown table format"""
        lines = text.strip().split('\n')
        data = []
        header_found = False

        for line in lines:
            if not line.strip() or '---' in line:
                continue

            if '|' in line:
                parts = [p.strip() for p in line.split('|')]
                parts = [p for p in parts if p]  # Remove empty

                if not header_found:
                    header_found = True
                    continue

                if len(parts) >= 4:
                    data.append({
                        '公司名': parts[0],
                        '官网': parts[1] if len(parts) > 1 else '',
                        '招聘邮箱': parts[2] if len(parts) > 2 else '待查',
                        '城市': parts[3] if len(parts) > 3 else '',
                        '业务描述': parts[4] if len(parts) > 4 else '',
                        '融资阶段': parts[5] if len(parts) > 5 else '',
                        '特殊要求': ''
                    })

        return pd.DataFrame(data)

    def parse_json_list(self, text: str) -> pd.DataFrame:
        """Parse JSON list format"""
        try:
            data = json.loads(text)
            if isinstance(data, list):
                return pd.DataFrame(data)
        except json.JSONDecodeError:
            pass
        return pd.DataFrame()

    def auto_detect_and_import(self, input_file: str):
        """Auto detect format and import"""
        input_path = Path(input_file)

        if not input_path.exists():
            print(f"Error: File not found: {input_file}")
            return

        content = input_path.read_text(encoding='utf-8')

        # Try different parsers
        df = None

        if input_file.endswith('.json'):
            df = self.parse_json_list(content)
        elif '|' in content and '---' in content:
            df = self.parse_markdown_table(content)
        else:
            df = self.parse_csv_text(content)

        if df is None or df.empty:
            print("Failed to parse data")
            return

        # Clean data
        df = self._clean_data(df)

        # Save to Excel
        self._save_to_excel(df)

        print(f"✓ Imported {len(df)} companies to {self.output_file}")

    def _clean_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean and validate data"""
        # Remove duplicates
        df = df.drop_duplicates(subset=['公司名'])

        # Clean email field
        df['招聘邮箱'] = df['招聘邮箱'].apply(self._clean_email)

        # Clean website
        df['官网'] = df['官网'].apply(self._clean_website)

        # Remove rows with no company name
        df = df[df['公司名'].notna() & (df['公司名'] != '')]

        return df

    def _clean_email(self, email: str) -> str:
        """Clean email field"""
        if pd.isna(email) or email in ['', '无', '未找到', '待查', 'N/A']:
            return '待查'
        # Basic email validation
        if '@' not in email:
            return '待查'
        return email.strip()

    def _clean_website(self, website: str) -> str:
        """Clean website field"""
        if pd.isna(website):
            return ''
        website = website.strip()
        # Add https if missing
        if website and not website.startswith('http'):
            website = 'https://' + website
        return website

    def _save_to_excel(self, df: pd.DataFrame):
        """Save to Excel with proper formatting"""
        # Check if file exists
        if Path(self.output_file).exists():
            # Append to existing
            existing_df = pd.read_excel(self.output_file)
            df = pd.concat([existing_df, df], ignore_index=True)
            df = df.drop_duplicates(subset=['公司名'])

        # Ensure all required columns
        required_columns = [
            '公司名', '官网', '招聘邮箱', '城市',
            '业务描述', '融资阶段', '特殊要求'
        ]

        for col in required_columns:
            if col not in df.columns:
                df[col] = ''

        df = df[required_columns]

        # Save
        df.to_excel(self.output_file, index=False)

    def import_from_text(self, text: str):
        """Import directly from text string"""
        temp_file = Path("temp_import.txt")
        temp_file.write_text(text, encoding='utf-8')
        self.auto_detect_and_import(str(temp_file))
        temp_file.unlink()


def interactive_import():
    """Interactive import interface"""
    print("\n=== 公司数据导入工具 ===\n")
    print("支持格式:")
    print("  1. CSV (逗号分隔)")
    print("  2. Markdown表格")
    print("  3. JSON列表")
    print("\n")

    importer = CompanyDataImporter()

    choice = input("选择导入方式:\n1. 从文件导入\n2. 直接粘贴文本\n\n请选择 (1/2): ").strip()

    if choice == '1':
        file_path = input("请输入文件路径: ").strip()
        importer.auto_detect_and_import(file_path)

    elif choice == '2':
        print("\n请粘贴公司数据 (按Ctrl+Z然后Enter结束):\n")
        lines = []
        try:
            while True:
                line = input()
                lines.append(line)
        except EOFError:
            pass

        text = '\n'.join(lines)
        importer.import_from_text(text)

    print("\n✓ 导入完成！请查看 target_companies.xlsx")


if __name__ == "__main__":
    interactive_import()
