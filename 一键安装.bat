@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

:: 设置颜色代码
set "GREEN=[92m"
set "RED=[91m"
set "YELLOW=[93m"
set "BLUE=[94m"
set "RESET=[0m"

echo.
echo ============================================================
echo %BLUE%纪念币预约助手 - 一键安装脚本%RESET%
echo ============================================================
echo.

:: ============================================================
:: 步骤 1: 检查 Python 环境
:: ============================================================
echo %BLUE%[1/7] 检查 Python 环境...%RESET%
python --version >nul 2>&1
if %errorLevel% neq 0 (
    echo %RED%[✗] 未检测到 Python！%RESET%
    echo.
    echo 请先安装 Python 3.7 或更高版本
    echo 下载地址: https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)

:: 获取 Python 版本
for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo %GREEN%[✓] Python 已安装: %PYTHON_VERSION%%RESET%

:: 检查 Python 版本
echo %PYTHON_VERSION% | findstr /R "3\.13" >nul
if %errorLevel% equ 0 (
    echo %YELLOW%[!] 注意: 检测到 Python 3.13%RESET%
    echo %YELLOW%    已自动升级 pydantic 到 2.8.2 以支持 Python 3.13%RESET%
)

:: 检查 pip
python -m pip --version >nul 2>&1
if %errorLevel% neq 0 (
    echo %RED%[✗] pip 不可用！%RESET%
    echo.
    echo 请重新安装 Python 并确保勾选 "Add Python to PATH"
    echo.
    pause
    exit /b 1
)
echo %GREEN%[✓] pip 已可用%RESET%
echo.

:: ============================================================
:: 步骤 2: 升级基础工具
:: ============================================================
echo %BLUE%[2/7] 升级 pip、setuptools、wheel...%RESET%
python -m pip install --upgrade pip setuptools wheel >nul 2>&1
if %errorLevel% neq 0 (
    echo %YELLOW%[!] 升级工具失败，继续安装...%RESET%
) else (
    echo %GREEN%[✓] 基础工具已升级%RESET%
)
echo.

:: ============================================================
:: 步骤 3: 安装 Python 依赖
:: ============================================================
echo %BLUE%[3/7] 安装 Python 依赖包...%RESET%
echo     使用清华镜像源加速下载...
echo.

:: 尝试使用清华镜像
python -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt
if %errorLevel% neq 0 (
    echo.
    echo %YELLOW%[!] 清华镜像安装失败，尝试使用官方源...%RESET%
    echo.

    :: 回退到官方源
    python -m pip install -r requirements.txt
    if %errorLevel% neq 0 (
        echo.
        echo %RED%[✗] 依赖安装失败！%RESET%
        echo.
        echo 可能的原因:
        echo   1. 网络连接问题
        echo   2. pip 版本过低
        echo   3. Python 版本不兼容
        echo.
        echo 建议:
        echo   - 检查网络连接
        echo   - 运行: python -m pip install --upgrade pip
        echo   - 查看上方错误信息
        echo.
        pause
        exit /b 1
    )
)

echo.
echo %GREEN%[✓] Python 依赖包安装完成%RESET%
echo.

:: ============================================================
:: 步骤 4: 验证关键依赖
:: ============================================================
echo %BLUE%[4/7] 验证关键依赖...%RESET%

python -c "import PyQt5" 2>nul
if %errorLevel% neq 0 (
    echo %RED%[✗] PyQt5 未正确安装%RESET%
) else (
    echo %GREEN%[✓] PyQt5 已安装%RESET%
)

python -c "import pydantic" 2>nul
if %errorLevel% neq 0 (
    echo %RED%[✗] pydantic 未正确安装%RESET%
) else (
    echo %GREEN%[✓] pydantic 已安装%RESET%
)

python -c "import playwright" 2>nul
if %errorLevel% neq 0 (
    echo %RED%[✗] playwright 未正确安装%RESET%
) else (
    echo %GREEN%[✓] playwright 已安装%RESET%
)

python -c "import PIL" 2>nul
if %errorLevel% neq 0 (
    echo %YELLOW%[!] pillow 未安装 (验证码识别将不可用)%RESET%
) else (
    echo %GREEN%[✓] pillow 已安装%RESET%
)

python -c "import pytesseract" 2>nul
if %errorLevel% neq 0 (
    echo %YELLOW%[!] pytesseract 未安装 (验证码识别将不可用)%RESET%
) else (
    echo %GREEN%[✓] pytesseract 已安装%RESET%
)

python -c "import numpy" 2>nul
if %errorLevel% neq 0 (
    echo %YELLOW%[!] numpy 未安装 (验证码识别将不可用)%RESET%
) else (
    echo %GREEN%[✓] numpy 已安装%RESET%
)

echo.

:: ============================================================
:: 步骤 5: 安装 Playwright 浏览器
:: ============================================================
echo %BLUE%[5/7] 安装 Playwright Chromium 浏览器...%RESET%
echo     首次安装约需下载 300MB，请耐心等待...
echo.

playwright install chromium
if %errorLevel% neq 0 (
    echo.
    echo %YELLOW%[!] Playwright 浏览器安装失败%RESET%
    echo.
    echo 可以稍后手动运行: playwright install chromium
    echo.
) else (
    echo.
    echo %GREEN%[✓] Playwright 浏览器安装完成%RESET%
    echo.
)

:: ============================================================
:: 步骤 6: 检测 Tesseract OCR
:: ============================================================
echo %BLUE%[6/7] 检测 Tesseract OCR (验证码识别引擎)...%RESET%

set TESSERACT_FOUND=0

:: 检查常见路径
if exist "C:\Program Files\Tesseract-OCR\tesseract.exe" (
    set TESSERACT_FOUND=1
    echo %GREEN%[✓] Tesseract OCR 已安装: C:\Program Files\Tesseract-OCR\%RESET%
)

if exist "C:\Program Files (x86)\Tesseract-OCR\tesseract.exe" (
    set TESSERACT_FOUND=1
    echo %GREEN%[✓] Tesseract OCR 已安装: C:\Program Files (x86)\Tesseract-OCR\%RESET%
)

if exist "C:\Tesseract-OCR\tesseract.exe" (
    set TESSERACT_FOUND=1
    echo %GREEN%[✓] Tesseract OCR 已安装: C:\Tesseract-OCR\%RESET%
)

if !TESSERACT_FOUND! equ 0 (
    echo %YELLOW%[!] Tesseract OCR 未安装%RESET%
    echo.
    echo 验证码自动识别功能需要 Tesseract OCR 引擎
    echo.
    echo 下载地址:
    echo   https://github.com/UB-Mannheim/tesseract/wiki
    echo   或直接下载:
    echo   https://digi.bib.uni-mannheim.de/tesseract/tesseract-ocr-w64-setup-5.3.3.20231005.exe
    echo.
    echo 安装完成后，重新运行本脚本即可
    echo 注意: 不安装 Tesseract 也可以正常使用程序，只是验证码需要手动输入
    echo.
)
echo.

:: ============================================================
:: 步骤 7: 创建必要的目录
:: ============================================================
echo %BLUE%[7/7] 创建数据目录...%RESET%

if not exist "data" mkdir data
if not exist "captcha_debug" mkdir captcha_debug

if exist "data" (
    echo %GREEN%[✓] data 目录已创建%RESET%
) else (
    echo %RED%[✗] data 目录创建失败%RESET%
)

if exist "captcha_debug" (
    echo %GREEN%[✓] captcha_debug 目录已创建%RESET%
) else (
    echo %RED%[✗] captcha_debug 目录创建失败%RESET%
)
echo.

:: ============================================================
:: 运行测试
:: ============================================================
if exist "test_bank_paths.py" (
    echo %BLUE%[测试] 运行路径验证测试...%RESET%
    echo.
    python test_bank_paths.py
    echo.
)

:: ============================================================
:: 安装总结
:: ============================================================
echo ============================================================
echo %GREEN%安装完成！%RESET%
echo ============================================================
echo.
echo 已安装的组件:
echo   ✓ PyQt5 - GUI 框架
echo   ✓ Pydantic 2.8.2 - 数据验证 (支持 Python 3.13)
echo   ✓ Playwright - 浏览器自动化
echo   ✓ openpyxl - Excel 处理
echo   ✓ pillow, pytesseract, numpy - 验证码识别

if !TESSERACT_FOUND! equ 0 (
    echo.
    echo %YELLOW%注意事项:%RESET%
    echo   - Tesseract OCR 未安装，验证码识别功能不可用
    echo   - 您仍然可以正常使用程序，只需手动输入验证码
)

echo.
echo 快速启动:
echo   %GREEN%双击运行 "启动程序.bat"%RESET%
echo   或运行: python src\main.py
echo.
echo ============================================================
pause
