"""
公司数据管理模块
"""
import json
import pandas as pd
from pathlib import Path
from typing import Optional, List, Dict, Any

from ai_job_apply.core.config import get_config
from ai_job_apply.utils.helpers import clean_email, clean_website


class CompanyDataManager:
    """公司数据导入和管理"""

    REQUIRED_COLUMNS = ["公司名", "官网", "招聘邮箱", "城市", "业务描述", "融资阶段", "特殊要求"]

    def __init__(self, companies_file: Optional[Path] = None):
        config = get_config()
        self.companies_file = companies_file or config.companies_file

    def load_companies(self) -> pd.DataFrame:
        """加载公司列表"""
        if not self.companies_file.exists():
            return self._create_empty_dataframe()
        return pd.read_excel(self.companies_file)

    def _create_empty_dataframe(self) -> pd.DataFrame:
        """创建空的DataFrame，包含所有必需列"""
        return pd.DataFrame(columns=self.REQUIRED_COLUMNS)

    def save_companies(self, df: pd.DataFrame):
        """保存公司列表到Excel"""
        # 确保目录存在
        self.companies_file.parent.mkdir(parents=True, exist_ok=True)
        # 确保包含所有必需列
        for col in self.REQUIRED_COLUMNS:
            if col not in df.columns:
                df[col] = ""
        df = df[self.REQUIRED_COLUMNS]
        df.to_excel(self.companies_file, index=False)

    def add_company(self, company_data: Dict[str, Any]) -> bool:
        """添加单个公司"""
        df = self.load_companies()

        # 检查是否已存在
        if company_data.get("公司名") in df["公司名"].values:
            return False

        # 清理数据
        company_data["招聘邮箱"] = clean_email(company_data.get("招聘邮箱"))
        company_data["官网"] = clean_website(company_data.get("官网"))

        # 添加到DataFrame
        new_row = {col: company_data.get(col, "") for col in self.REQUIRED_COLUMNS}
        df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)

        self.save_companies(df)
        return True

    def import_from_file(self, input_file: Path) -> int:
        """从文件导入公司数据，返回导入数量"""
        if not input_file.exists():
            raise FileNotFoundError(f"文件不存在: {input_file}")

        content = input_file.read_text(encoding="utf-8")
        suffix = input_file.suffix.lower()

        if suffix == ".json":
            df = self._parse_json(content)
        elif suffix in [".xlsx", ".xls"]:
            df = pd.read_excel(input_file)
        elif suffix == ".tsv":
            df = pd.read_csv(input_file, sep="\t")
        elif suffix == ".csv":
            df = pd.read_csv(input_file)
        elif "|" in content and "---" in content:
            df = self._parse_markdown_table(content)
        else:
            df = self._parse_csv_text(content)

        if df is None or df.empty:
            return 0

        # 清理并合并数据
        df = self._clean_data(df)
        return self._merge_companies(df)

    def import_from_text(self, text: str) -> int:
        """从文本导入公司数据"""
        if text.strip().startswith("["):
            df = self._parse_json(text)
        elif "|" in text and "---" in text:
            df = self._parse_markdown_table(text)
        else:
            df = self._parse_csv_text(text)

        if df is None or df.empty:
            return 0

        df = self._clean_data(df)
        return self._merge_companies(df)

    def _parse_json(self, text: str) -> Optional[pd.DataFrame]:
        """解析JSON格式"""
        try:
            data = json.loads(text)
            if isinstance(data, list):
                return pd.DataFrame(data)
        except json.JSONDecodeError:
            pass
        return None

    def _parse_markdown_table(self, text: str) -> pd.DataFrame:
        """解析Markdown表格"""
        lines = text.strip().split("\n")
        data = []
        header_found = False

        for line in lines:
            if not line.strip() or "---" in line:
                continue

            if "|" in line:
                parts = [p.strip() for p in line.split("|")]
                parts = [p for p in parts if p]

                if not header_found:
                    header_found = True
                    continue

                if len(parts) >= 4:
                    data.append(
                        {
                            "公司名": parts[0],
                            "官网": parts[1] if len(parts) > 1 else "",
                            "招聘邮箱": parts[2] if len(parts) > 2 else "待查",
                            "城市": parts[3] if len(parts) > 3 else "",
                            "业务描述": parts[4] if len(parts) > 4 else "",
                            "融资阶段": parts[5] if len(parts) > 5 else "",
                            "特殊要求": "",
                        }
                    )

        return pd.DataFrame(data)

    def _parse_csv_text(self, text: str) -> pd.DataFrame:
        """解析CSV格式文本"""
        lines = text.strip().split("\n")
        data = []

        for line in lines:
            if not line.strip() or line.startswith("#"):
                continue

            if "," in line:
                parts = [p.strip() for p in line.split(",")]
            elif "|" in line:
                parts = [p.strip() for p in line.split("|")]
            else:
                continue

            if len(parts) >= 4:
                data.append(
                    {
                        "公司名": parts[0],
                        "官网": parts[1] if len(parts) > 1 else "",
                        "招聘邮箱": parts[2] if len(parts) > 2 else "待查",
                        "城市": parts[3] if len(parts) > 3 else "",
                        "业务描述": parts[4] if len(parts) > 4 else "",
                        "融资阶段": parts[5] if len(parts) > 5 else "",
                        "特殊要求": parts[6] if len(parts) > 6 else "",
                    }
                )

        return pd.DataFrame(data)

    def _clean_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """清理和验证数据"""
        # 移除重复
        if "公司名" in df.columns:
            df = df.drop_duplicates(subset=["公司名"])

        # 清理邮箱
        if "招聘邮箱" in df.columns:
            df["招聘邮箱"] = df["招聘邮箱"].apply(clean_email)

        # 清理网站
        if "官网" in df.columns:
            df["官网"] = df["官网"].apply(clean_website)

        # 移除无公司名的行
        if "公司名" in df.columns:
            df = df[df["公司名"].notna() & (df["公司名"] != "")]

        return df

    def _merge_companies(self, new_df: pd.DataFrame) -> int:
        """合并新公司到现有列表，返回新增数量"""
        existing_df = self.load_companies()

        # 获取现有公司名列表
        existing_names = set(existing_df["公司名"].tolist()) if not existing_df.empty else set()

        # 过滤已存在的公司
        if "公司名" in new_df.columns:
            new_companies = new_df[~new_df["公司名"].isin(existing_names)]
        else:
            new_companies = new_df

        if new_companies.empty:
            return 0

        # 合并
        merged_df = pd.concat([existing_df, new_companies], ignore_index=True)
        self.save_companies(merged_df)

        return len(new_companies)

    def list_companies(self, city: Optional[str] = None, has_email: Optional[bool] = None) -> List[Dict]:
        """列出公司，支持筛选"""
        df = self.load_companies()

        if city:
            df = df[df["城市"].str.contains(city, na=False)]

        if has_email is True:
            df = df[(df["招聘邮箱"].notna()) & (df["招聘邮箱"] != "待查") & (df["招聘邮箱"] != "")]
        elif has_email is False:
            df = df[(df["招聘邮箱"].isna()) | (df["招聘邮箱"] == "待查") | (df["招聘邮箱"] == "")]

        return df.to_dict("records")

    def get_company(self, name: str) -> Optional[Dict]:
        """获取单个公司信息"""
        df = self.load_companies()
        matches = df[df["公司名"] == name]
        if matches.empty:
            return None
        return matches.iloc[0].to_dict()

    def update_company(self, name: str, updates: Dict[str, Any]) -> bool:
        """更新公司信息"""
        df = self.load_companies()
        idx = df[df["公司名"] == name].index

        if len(idx) == 0:
            return False

        for key, value in updates.items():
            if key in df.columns:
                df.loc[idx[0], key] = value

        self.save_companies(df)
        return True

    def delete_company(self, name: str) -> bool:
        """删除公司"""
        df = self.load_companies()
        idx = df[df["公司名"] == name].index

        if len(idx) == 0:
            return False

        df = df.drop(idx)
        self.save_companies(df)
        return True

    def get_statistics(self) -> Dict[str, Any]:
        """获取统计信息"""
        df = self.load_companies()

        if df.empty:
            return {"total": 0, "by_city": {}, "with_email": 0, "without_email": 0}

        with_email = len(df[(df["招聘邮箱"].notna()) & (df["招聘邮箱"] != "待查") & (df["招聘邮箱"] != "")])

        return {
            "total": len(df),
            "by_city": df["城市"].value_counts().to_dict(),
            "with_email": with_email,
            "without_email": len(df) - with_email,
        }
