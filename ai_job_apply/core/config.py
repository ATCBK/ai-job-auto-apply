"""
配置管理模块

配置文件位置: ~/.ai-job-apply/config.yaml
"""
import os
from pathlib import Path
from typing import Optional, Dict, Any
import yaml


class Config:
    """配置管理类"""

    DEFAULT_CONFIG_DIR = Path.home() / ".ai-job-apply"
    DEFAULT_CONFIG_FILE = DEFAULT_CONFIG_DIR / "config.yaml"
    DEFAULT_DATA_DIR = DEFAULT_CONFIG_DIR / "data"
    DEFAULT_OUTPUT_DIR = DEFAULT_CONFIG_DIR / "output"

    # 默认配置
    DEFAULTS = {
        "openai": {
            "api_key": "",
            "base_url": "https://api.openai.com/v1",
            "model": "gpt-4o-mini",
            "model_advanced": "gpt-4o",
        },
        "email": {
            "sender": "",
            "password": "",
            "smtp_server": "smtp.gmail.com",
            "smtp_port": 587,
        },
        "boss_zhipin": {
            "default_keywords": "AI Agent",
            "default_cities": ["101010100"],  # 北京
            "max_jobs_per_run": 30,
        },
        "paths": {
            "companies_file": "target_companies.xlsx",
            "tracking_file": "application_tracking.xlsx",
            "resume_template": "resume_template.md",
        },
        "user": {
            "name": "",
            "phone": "",
            "email": "",
            "github": "",
        },
    }

    def __init__(self, config_path: Optional[Path] = None):
        self.config_dir = self.DEFAULT_CONFIG_DIR
        self.config_path = config_path or self.DEFAULT_CONFIG_FILE
        self.data_dir = self.DEFAULT_DATA_DIR
        self.output_dir = self.DEFAULT_OUTPUT_DIR
        self._config: Dict[str, Any] = {}
        self._load_config()

    def _ensure_dirs(self):
        """确保配置目录存在"""
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _load_config(self):
        """加载配置文件"""
        self._ensure_dirs()

        if self.config_path.exists():
            with open(self.config_path, "r", encoding="utf-8") as f:
                self._config = yaml.safe_load(f) or {}
        else:
            self._config = {}

        # 合并默认配置
        self._config = self._merge_defaults(self.DEFAULTS, self._config)

        # 从环境变量读取敏感信息
        self._load_from_env()

    def _merge_defaults(self, defaults: Dict, config: Dict) -> Dict:
        """递归合并默认配置"""
        result = defaults.copy()
        for key, value in config.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._merge_defaults(result[key], value)
            else:
                result[key] = value
        return result

    def _load_from_env(self):
        """从环境变量加载敏感配置"""
        env_mappings = {
            "OPENAI_API_KEY": ("openai", "api_key"),
            "OPENAI_BASE_URL": ("openai", "base_url"),
            "EMAIL_SENDER": ("email", "sender"),
            "EMAIL_PASSWORD": ("email", "password"),
            "SMTP_SERVER": ("email", "smtp_server"),
            "SMTP_PORT": ("email", "smtp_port"),
        }

        for env_var, (section, key) in env_mappings.items():
            value = os.getenv(env_var)
            if value:
                if section not in self._config:
                    self._config[section] = {}
                # 特殊处理端口号
                if key == "smtp_port":
                    value = int(value)
                self._config[section][key] = value

    def save(self):
        """保存配置到文件"""
        self._ensure_dirs()
        with open(self.config_path, "w", encoding="utf-8") as f:
            yaml.dump(self._config, f, allow_unicode=True, default_flow_style=False)

    def get(self, *keys, default=None):
        """获取配置值，支持多级键"""
        value = self._config
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        return value

    def set(self, *keys, value):
        """设置配置值，支持多级键"""
        if len(keys) < 1:
            return

        config = self._config
        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]
        config[keys[-1]] = value

    def get_path(self, name: str) -> Path:
        """获取路径配置，返回绝对路径"""
        path_str = self.get("paths", name, default="")
        if not path_str:
            return self.data_dir / name

        path = Path(path_str)
        if path.is_absolute():
            return path
        return self.data_dir / path

    @property
    def openai_api_key(self) -> str:
        return self.get("openai", "api_key", default="")

    @property
    def openai_base_url(self) -> str:
        return self.get("openai", "base_url", default="https://api.openai.com/v1")

    @property
    def email_sender(self) -> str:
        return self.get("email", "sender", default="")

    @property
    def email_password(self) -> str:
        return self.get("email", "password", default="")

    @property
    def smtp_server(self) -> str:
        return self.get("email", "smtp_server", default="smtp.gmail.com")

    @property
    def smtp_port(self) -> int:
        return self.get("email", "smtp_port", default=587)

    @property
    def companies_file(self) -> Path:
        return self.get_path("companies_file")

    @property
    def tracking_file(self) -> Path:
        return self.get_path("tracking_file")

    @property
    def resume_template_file(self) -> Path:
        return self.get_path("resume_template")


# 全局配置实例
_config: Optional[Config] = None


def get_config() -> Config:
    """获取全局配置实例"""
    global _config
    if _config is None:
        _config = Config()
    return _config


def init_config(config_path: Optional[Path] = None) -> Config:
    """初始化全局配置"""
    global _config
    _config = Config(config_path)
    return _config
