@echo off
chcp 65001 >nul
echo ========================================
echo   AI实习岗位自动投递系统 v1.0
echo   为滕昌保量身定制
echo ========================================
echo.

REM 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到Python，请先安装Python 3.8+
    pause
    exit /b 1
)

REM 检查.env文件
if not exist .env (
    echo [警告] 未找到.env配置文件
    echo.
    choice /C YN /M "是否创建配置文件"
    if errorlevel 2 goto skip_env
    copy .env.example .env
    echo.
    echo ✓ 已创建 .env 文件
    echo.
    echo 请编辑 .env 文件，填入以下信息：
    echo   1. OPENAI_API_KEY
    echo   2. EMAIL_SENDER 和 EMAIL_PASSWORD
    echo.
    echo 配置完成后，重新运行本脚本。
    pause
    exit /b 0
)
:skip_env

REM 检查依赖
if not exist venv (
    echo [1/3] 创建虚拟环境...
    python -m venv venv
)

echo [2/3] 激活虚拟环境...
call venv\Scripts\activate.bat

echo [3/3] 安装依赖...
pip install -r requirements.txt -q

REM 检查Excel文件
if not exist target_companies.xlsx (
    echo.
    echo [提示] 未找到 target_companies.xlsx
    echo 建议：查看 RESEARCH_REPORT.md 中的66家公司列表
    echo 或手动创建 target_companies.xlsx
    echo.
)

echo.
echo ========================================
echo   准备就绪！
echo ========================================
echo.
echo 快速开始：
echo   1. 查看公司列表：notepad target_companies.xlsx
echo   2. 生成投递内容：python main.py
echo   3. 启动控制台：python cli.py
echo.
echo 文档：
echo   - QUICKSTART.md   (10分钟快速上手)
echo   - README.md       (完整文档)
echo   - PROJECT_OVERVIEW.md (项目说明)
echo   - RESEARCH_REPORT.md  (66家公司研究报告)
echo.

REM 询问是否直接启动
choice /C YN /M "是否现在启动控制台"
if errorlevel 2 goto end

python cli.py

:end
echo.
echo 感谢使用！祝投递顺利！
pause
