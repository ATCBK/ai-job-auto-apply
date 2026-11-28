# AI Job Auto Apply

> 🚀 AI实习/工作岗位自动化投递系统

针对AI Agent、大模型应用、AI全栈等岗位的自动化求职投递工具。支持邮件批量投递、Boss直聘自动投递、投递效果追踪。

## ✨ 功能特性

- **📧 邮件批量投递** - 自动发送求职邮件，支持QQ邮箱/Gmail
- **🤖 Boss直聘自动投递** - Selenium自动化，一键投递多个职位
- **📊 77家AI初创公司数据库** - 精选小型AI初创公司，含招聘邮箱
- **📈 投递效果追踪** - 自动记录回复率、面试率
- **🎯 智能匹配** - 按公司规模、融资阶段、业务方向优先级排序

## 📦 包含数据

| 文件 | 说明 |
|------|------|
| `AI初创公司投递清单_最终版.xlsx` | 77家AI初创公司（有邮箱） |
| `beijing_ai_startups.tsv` | 北京39家AI初创 |
| `shanghai_shenzhen_ai_startups.tsv` | 上海25家+深圳15家 |
| `small_startups_other_cities.tsv` | 杭州/成都/其他30家 |

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env 填入：
# - DEEPSEEK_API_KEY（可选，用于AI生成内容）
# - EMAIL_SENDER（QQ邮箱）
# - EMAIL_PASSWORD（QQ邮箱授权码）
```

### 3. 启动

```bash
# 交互式控制台
python cli.py

# 或直接运行
python main.py          # 生成投递内容
python send_emails.py   # 发送邮件
python tracker.py       # 查看统计
```

## 📁 项目结构

```
auto_apply/
├── cli.py                 # 交互式控制台（主入口）
├── main.py                # 内容生成引擎
├── send_emails.py         # 邮件批量发送
├── web_auto_apply.py      # Boss直聘自动投递
├── tracker.py             # 效果追踪分析
├── import_companies.py    # 公司数据导入
├── merge_companies.py     # 数据合并工具
├── test_api.py            # API测试工具
│
├── .env.example           # 环境变量模板
├── requirements.txt       # Python依赖
├── start.bat              # Windows一键启动
│
├── resume_template.md     # 简历模板
├── target_companies_template.tsv  # 公司列表模板
│
├── README.md              # 本文件
├── QUICKSTART.md          # 快速上手指南
├── PROJECT_OVERVIEW.md    # 项目详解
└── RESEARCH_REPORT.md     # 公司研究报告
```

## 📊 公司数据统计

通过4个并行AI Agent研究，收集了：

- **总计**: 206家公司
- **有邮箱**: 77家
- **Tier 1 高优先级**: 63家
- **Tier 2 中优先级**: 14家

### 城市分布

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

## 🔧 配置说明

### QQ邮箱配置

1. 登录 [mail.qq.com](https://mail.qq.com)
2. 设置 → 账户 → POP3/IMAP/SMTP服务
3. 开启服务并生成授权码
4. 在 `.env` 中填入：

```env
EMAIL_SENDER=你的QQ邮箱@qq.com
EMAIL_PASSWORD=授权码（不是QQ密码）
SMTP_SERVER=smtp.qq.com
SMTP_PORT=465
```

### API配置（可选）

如需AI生成个性化内容：

```env
DEEPSEEK_API_KEY=sk-xxx
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1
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

## 📄 License

MIT License

## 🤝 贡献

欢迎提Issue和PR！

---

**祝求职顺利！** 🎉
