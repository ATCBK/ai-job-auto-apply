# AI Job Auto Apply

> 🚀 AI实习/工作岗位自动化投递CLI工具

针对AI Agent、大模型应用、AI全栈等岗位的自动化求职投递工具。支持邮件批量投递、Boss直聘自动投递、投递效果追踪。

## 📦 安装

```bash
# 从PyPI安装（发布后）
pip install ai-job-apply

# 从GitHub安装
pip install git+https://github.com/ATCBK/ai-job-auto-apply.git

# 本地开发安装
git clone https://github.com/ATCBK/ai-job-auto-apply.git
cd ai-job-auto-apply
pip install -e .
```

## 🚀 快速开始

```bash
# 1. 初始化配置
ai-job-apply init

# 2. 配置邮箱
ai-job-apply config set email.sender "your@qq.com"
ai-job-apply config set email.password "授权码"

# 3. 查看公司列表
ai-job-apply companies list

# 4. 生成邮件内容
ai-job-apply email generate

# 5. 发送邮件
ai-job-apply email send --dry-run    # 预览
ai-job-apply email send              # 实际发送

# 6. 查看投递状态
ai-job-apply track status
```

## 📋 命令列表

```bash
ai-job-apply --help                    # 显示帮助
ai-job-apply --version                 # 显示版本

# 初始化
ai-job-apply init                      # 初始化配置文件

# 配置管理
ai-job-apply config show               # 显示当前配置
ai-job-apply config set KEY VALUE      # 设置配置项
ai-job-apply config path               # 显示配置文件路径

# 公司管理
ai-job-apply companies list            # 列出所有公司
ai-job-apply companies list --city 北京  # 按城市筛选
ai-job-apply companies list --tier 1   # 按优先级筛选
ai-job-apply companies import FILE     # 从文件导入公司
ai-job-apply companies export FILE     # 导出公司列表
ai-job-apply companies search KEYWORD  # 搜索公司

# 邮件管理
ai-job-apply email template show       # 显示邮件模板
ai-job-apply email template set FILE   # 设置邮件模板
ai-job-apply email generate            # 生成所有邮件
ai-job-apply email generate --company "公司名"  # 为指定公司生成
ai-job-apply email preview COMPANY     # 预览邮件内容
ai-job-apply email send                # 发送所有邮件
ai-job-apply email send --company "公司名"  # 发送给指定公司
ai-job-apply email send --dry-run      # 模拟发送

# 投递追踪
ai-job-apply track status              # 查看投递状态统计
ai-job-apply track update COMPANY      # 更新某公司状态
ai-job-apply track export              # 导出追踪报告

# Boss直聘
ai-job-apply boss login                # Boss直聘登录
ai-job-apply boss search KEYWORD       # 搜索职位
ai-job-apply boss apply                # 自动投递
ai-job-apply boss apply --max 30       # 限制投递数量
```

## 📊 内置数据

包含77家精选AI初创公司数据（有招聘邮箱）：

| 城市 | 数量 |
|------|------|
| 北京 | 34家 |
| 上海 | 25家 |
| 深圳 | 15家 |
| 杭州 | 2家 |
| 其他 | 1家 |

### 推荐公司（AI Agent方向）

1. **持续低熵** - jobs@lowentropy.ai（北京，AI Agent平台）
2. **要务数智** - hr@jxxqtech.com（杭州，AI获客Agent）
3. **无限光年** - hr@infinigence.com（北京，Agent营销）
4. **弘玑科技** - hr@cyclone-robotics.com（上海，RPA+AI）
5. **幂律智能** - contact@modulus.ai（北京，法律AI）

## ⚙️ 配置说明

配置文件位置：`~/.ai-job-apply/config.yaml`

### QQ邮箱配置

```yaml
email:
  sender: "your@qq.com"
  password: "授权码"  # 不是QQ密码
  smtp_server: "smtp.qq.com"
  smtp_port: 465
```

### API配置（可选，用于AI生成内容）

```yaml
openai:
  api_key: "sk-xxx"
  base_url: "https://api.deepseek.com/v1"
  model: "deepseek-chat"
```

## 📁 项目结构

```
ai_job_apply/
├── __init__.py          # 包入口
├── __main__.py          # python -m 入口
├── cli.py               # Click CLI命令
├── core/
│   ├── config.py        # 配置管理
│   ├── email_sender.py  # 邮件发送
│   ├── content_generator.py  # AI内容生成
│   ├── tracker.py       # 投递追踪
│   └── boss_zhipin.py   # Boss直聘自动化
├── data/
│   ├── companies.py     # 公司数据管理
│   └── templates/       # 邮件模板
└── utils/
    └── helpers.py       # 工具函数
```

## 📈 使用建议

### 投递策略

1. **第一周**: 精准投递Top 20公司，人工检查每封邮件
2. **第二周**: 批量投递剩余Tier 1公司
3. **第三周**: 覆盖Tier 2公司 + Boss直聘补充

### 注意事项

- 邮件投递建议每天不超过50封
- Boss直聘建议每天不超过30个职位
- 重点公司建议人工润色邮件内容
- 72小时未回复可发follow-up

## 🔧 开发

```bash
# 克隆项目
git clone https://github.com/ATCBK/ai-job-auto-apply.git
cd ai-job-auto-apply

# 安装开发依赖
pip install -e ".[dev]"

# 运行测试
pytest

# 代码格式化
black ai_job_apply/
```

## 📄 License

MIT License

## 🤝 贡献

欢迎提Issue和PR！

---

**祝求职顺利！** 🎉
