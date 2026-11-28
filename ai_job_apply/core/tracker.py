"""
投递追踪模块
"""
import json
import pandas as pd
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any

from ai_job_apply.core.config import get_config


class ApplicationTracker:
    """投递效果追踪分析"""

    COLUMNS = [
        "公司名",
        "城市",
        "业务描述",
        "投递日期",
        "投递渠道",
        "是否回复",
        "回复日期",
        "面试邀请",
        "面试日期",
        "最终结果",
        "备注",
        "匹配度",
        "招聘邮箱",
    ]

    def __init__(self, tracking_file: Optional[Path] = None):
        config = get_config()
        self.tracking_file = tracking_file or config.tracking_file
        self.output_dir = config.output_dir / "generated_emails"

    def _ensure_file(self) -> pd.DataFrame:
        """确保追踪文件存在"""
        if self.tracking_file.exists():
            return pd.read_excel(self.tracking_file)

        # 确保目录存在
        self.tracking_file.parent.mkdir(parents=True, exist_ok=True)

        # 创建空文件
        df = pd.DataFrame(columns=self.COLUMNS)
        df.to_excel(self.tracking_file, index=False)
        return df

    def _save(self, df: pd.DataFrame):
        """保存追踪数据"""
        df.to_excel(self.tracking_file, index=False)

    def import_generated_applications(self) -> int:
        """从生成的申请中导入记录"""
        df = self._ensure_file()
        imported = 0

        if not self.output_dir.exists():
            return 0

        for company_dir in self.output_dir.iterdir():
            if not company_dir.is_dir():
                continue

            company_name = company_dir.name

            # 跳过已存在的
            if company_name in df["公司名"].values:
                continue

            # 加载公司信息
            info_file = company_dir / "company_info.json"
            analysis_file = company_dir / "analysis.json"

            if not info_file.exists():
                continue

            info = json.loads(info_file.read_text(encoding="utf-8"))
            analysis = json.loads(analysis_file.read_text(encoding="utf-8")) if analysis_file.exists() else {}

            # 添加记录
            new_row = {
                "公司名": company_name,
                "城市": info.get("城市", ""),
                "业务描述": info.get("业务描述", ""),
                "投递日期": "",
                "投递渠道": "",
                "是否回复": "否",
                "回复日期": "",
                "面试邀请": "否",
                "面试日期": "",
                "最终结果": "待定",
                "备注": "",
                "匹配度": analysis.get("匹配度", ""),
                "招聘邮箱": info.get("招聘邮箱", ""),
            }

            df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
            imported += 1

        self._save(df)
        return imported

    def add_application(
        self,
        company_name: str,
        city: str = "",
        description: str = "",
        channel: str = "邮件",
        email: str = "",
    ) -> bool:
        """添加投递记录"""
        df = self._ensure_file()

        if company_name in df["公司名"].values:
            return False

        new_row = {
            "公司名": company_name,
            "城市": city,
            "业务描述": description,
            "投递日期": datetime.now().strftime("%Y-%m-%d"),
            "投递渠道": channel,
            "是否回复": "否",
            "回复日期": "",
            "面试邀请": "否",
            "面试日期": "",
            "最终结果": "待定",
            "备注": "",
            "匹配度": "",
            "招聘邮箱": email,
        }

        df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
        self._save(df)
        return True

    def mark_as_sent(self, company_name: str, channel: str = "邮件") -> bool:
        """标记为已投递"""
        df = self._ensure_file()
        idx = df[df["公司名"] == company_name].index

        if len(idx) == 0:
            return False

        df.loc[idx[0], "投递日期"] = datetime.now().strftime("%Y-%m-%d")
        df.loc[idx[0], "投递渠道"] = channel
        self._save(df)
        return True

    def update_response(
        self,
        company_name: str,
        replied: bool = False,
        interview: bool = False,
        result: Optional[str] = None,
        notes: str = "",
    ) -> bool:
        """更新回复状态"""
        df = self._ensure_file()
        idx = df[df["公司名"] == company_name].index

        if len(idx) == 0:
            return False

        if replied:
            df.loc[idx[0], "是否回复"] = "是"
            df.loc[idx[0], "回复日期"] = datetime.now().strftime("%Y-%m-%d")
        if interview:
            df.loc[idx[0], "面试邀请"] = "是"
            df.loc[idx[0], "面试日期"] = datetime.now().strftime("%Y-%m-%d")
        if result:
            df.loc[idx[0], "最终结果"] = result
        if notes:
            df.loc[idx[0], "备注"] = notes

        self._save(df)
        return True

    def get_statistics(self) -> Dict[str, Any]:
        """获取投递统计"""
        df = self._ensure_file()

        if df.empty:
            return {
                "total": 0,
                "sent": 0,
                "replied": 0,
                "interview": 0,
                "response_rate": 0,
                "interview_rate": 0,
                "by_city": {},
                "by_channel": {},
                "by_match_level": {},
            }

        sent = len(df[df["投递日期"].notna() & (df["投递日期"] != "")])
        replied = len(df[df["是否回复"] == "是"])
        interview = len(df[df["面试邀请"] == "是"])

        return {
            "total": len(df),
            "sent": sent,
            "replied": replied,
            "interview": interview,
            "response_rate": (replied / sent * 100) if sent > 0 else 0,
            "interview_rate": (interview / sent * 100) if sent > 0 else 0,
            "by_city": df["城市"].value_counts().to_dict(),
            "by_channel": df["投递渠道"].value_counts().to_dict(),
            "by_match_level": df["匹配度"].value_counts().to_dict(),
        }

    def get_pending_companies(self) -> List[str]:
        """获取未投递的公司列表"""
        df = self._ensure_file()
        pending = df[df["投递日期"].isna() | (df["投递日期"] == "")]
        return pending["公司名"].tolist()

    def get_all_records(self) -> List[Dict[str, Any]]:
        """获取所有记录"""
        df = self._ensure_file()
        return df.to_dict("records")

    def get_record(self, company_name: str) -> Optional[Dict[str, Any]]:
        """获取单条记录"""
        df = self._ensure_file()
        matches = df[df["公司名"] == company_name]
        if matches.empty:
            return None
        return matches.iloc[0].to_dict()
