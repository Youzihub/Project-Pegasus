# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a PyQt5-based bank website automation tool (纪念币预约助手) that helps users manage personal information and automate form filling on bank websites for commemorative coin reservations. The application uses Playwright for browser automation and includes intelligent form detection, captcha recognition, and multi-framework support.

## Development Commands

### Running the Application
```bash
python src/main.py
```

### Testing Components
```bash
# Test Tesseract OCR installation and captcha recognition
python test_tesseract.py

# Verify test bank HTML file paths
python test_bank_paths.py
```

### Installing Dependencies

**一键安装（推荐）：**
```bash
# Windows 用户：双击运行
一键安装.bat

# 或使用命令行
.\一键安装.bat
```

**手动安装：**
```bash
# 安装 Python 包
pip install -r requirements.txt

# 安装 Playwright 浏览器（必需）
playwright install chromium

# 可选：验证码识别需要 Tesseract OCR
# 下载地址: https://github.com/UB-Mannheim/tesseract/wiki
```

**最小化安装（不含验证码识别）：**
```bash
pip install -r requirements-minimal.txt
```

## Architecture Overview

### Core Design Patterns

**Service-Oriented Architecture**: The application separates concerns into distinct service layers:
- **UI Layer** ([src/ui/](src/ui/)): PyQt5 widgets for user interaction
- **Service Layer** ([src/services/](src/services/)): Business logic and automation
- **Model Layer** ([src/models/](src/models/)): Data models using Pydantic
- **Utils Layer** ([src/utils/](src/utils/)): Constants and configuration

### Key Components

**Form Filling Pipeline** (3-stage orchestration):
1. **Framework Detection** ([framework_detector.py](src/services/framework_detector.py))
   - Detects Vue 2/3, React, Angular, or vanilla JS
   - Waits for framework-specific readiness signals
   - Each framework has custom waiting logic to ensure DOM stability

2. **Field Location** ([smart_field_locator.py](src/services/smart_field_locator.py))
   - Multi-strategy fuzzy matching (label text, placeholder, attributes)
   - Confidence-based pattern matching with normalized text
   - Automatic exclusion of password/verification code fields
   - Supports both Chinese and English field labels

3. **Intelligent Filling** ([form_fill_orchestrator.py](src/services/form_fill_orchestrator.py))
   - Coordinates the entire form filling process
   - Implements retry logic with configurable delays
   - Post-fill verification to ensure 99% accuracy
   - Handles three field types: NAME, PHONE, ID_CARD

**Browser Automation** ([playwright_service.py](src/services/playwright_service.py)):
- Manages multiple browser contexts and pages
- Calculates window positions for vertical tiling layout
- Parallel page opening with concurrency limits (max 2 concurrent)
- Maps appointments to pages for tracking

**Captcha Recognition** ([captcha_recognizer.py](src/services/captcha_recognizer.py)):
- Tesseract OCR integration with automatic path detection (Windows)
- Multi-stage image preprocessing (grayscale, contrast, threshold, denoise)
- 4 PSM strategies with confidence scoring
- Debug mode saves processed images to [captcha_debug/](captcha_debug/)

### Data Flow

```
User Input (UI) → Data Service → Playwright Service → Browser Pages
                                        ↓
                              Form Fill Orchestrator
                                        ↓
        Framework Detector → Smart Field Locator → Captcha Recognizer
                                        ↓
                                  Form Fill Report
```

### Configuration System

All configurable parameters are centralized in [src/utils/constants.py](src/utils/constants.py):
- `BANKS`: Dictionary mapping bank names to URLs (supports both online URLs and local file:// paths)
- `FORM_FILL_CONFIG`: Timeouts, retry logic, verification settings
- `BROWSER_WINDOW_WIDTH/HEIGHT`: Window sizing for tiling
- Test bank paths use relative paths and auto-convert to `file://` URIs at runtime

## Important Implementation Details

### Relative Path Handling
Test bank HTML files are located in [测试/](测试/) directory. The system automatically converts relative paths to absolute `file://` URIs, supporting:
- Cross-platform compatibility (Windows/Linux/Mac)
- Chinese characters in paths with proper URL encoding
- Project portability (no hardcoded paths)

### Framework-Specific Waiting
Each JS framework requires different ready-state detection:
- **Vue 2/3**: Waits for `app._isMounted` or component render completion
- **React**: Waits for React DevTools hook and component tree
- **Angular**: Waits for `ng.probe` and zone stabilization
- **Vanilla**: Basic DOM ready and network idle

### Field Matching Strategy
The [smart_field_locator.py](src/services/smart_field_locator.py) uses a confidence-based approach:
1. Extracts all text near input fields (labels, placeholders, attributes)
2. Normalizes text (removes spaces, punctuation, converts to lowercase)
3. Matches against pattern library with confidence scores (0.65-1.0)
4. Excludes validation code and password fields automatically
5. Returns highest-confidence match for each field type

### Error Handling
- All async operations have configurable timeouts
- Retry logic with exponential backoff (300ms, 600ms, 1000ms)
- Post-fill verification re-attempts on failure (max 3 attempts)
- Graceful degradation when Tesseract/captcha recognition unavailable

## Project-Specific Constraints

### Python Version
- Requires Python 3.7+ (uses type hints and asyncio)
- PyQt5 5.15.10 (not PyQt6 or PySide6 in production, despite mentions in docs)

### Tesseract OCR Setup
Windows paths are hardcoded in [captcha_recognizer.py](src/services/captcha_recognizer.py:26-31):
```python
possible_paths = [
    r'C:\Program Files\Tesseract-OCR\tesseract.exe',
    r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
    r'C:\Tesseract-OCR\tesseract.exe',
]
```

### Data Persistence
- User data: [data/user_info.json](data/user_info.json)
- Bank settings: [data/bank_settings.json](data/bank_settings.json)
- No database backend; uses JSON file storage

### Browser Automation Limitations
- Only Chromium browser supported via Playwright
- Headless mode disabled by default (headless=False for user visibility)
- Window management assumes 1920x1080 screen resolution

## Adding New Features

### Adding a New Bank
Edit [src/utils/constants.py](src/utils/constants.py):
```python
BANKS = {
    "新银行名称": "https://bank-url.com",
}
```

### Adding a New Field Type
1. Add to `FieldType` enum in [src/models/form_fill_result.py](src/models/form_fill_result.py)
2. Add patterns to `FIELD_PATTERNS` in [src/services/smart_field_locator.py](src/services/smart_field_locator.py)
3. Update `fill_form()` loop in [src/services/form_fill_orchestrator.py](src/services/form_fill_orchestrator.py:56)

### Modifying Form Fill Behavior
Adjust timeouts and retry logic in [src/utils/constants.py](src/utils/constants.py):
```python
FORM_FILL_CONFIG = {
    "field_fill_timeout": 8000,           # Single field timeout
    "max_attempts_per_strategy": 3,       # Retry count per strategy
    "enable_post_fill_verification": True # Verify after fill
}
```

## Debugging Tips

### Enable Detailed Logging
Set in [constants.py](src/utils/constants.py):
```python
"enable_detailed_logging": True
```

### Save Captcha Debug Images
```python
"save_captcha_debug_images": True  # Images saved to captcha_debug/
```

### Check Framework Detection
Console output shows detected framework:
```
[框架检测] 检测到框架: vue2
[框架等待] Vue2应用已就绪
```

### Verify Field Matching
Look for confidence scores in logs:
```
[字段定位] 找到字段 NAME，置信度 1.0，策略: label_text
```

## Installation Troubleshooting

### Python 3.13 Compatibility

**Issue:** Pydantic 2.5.3 fails to install on Python 3.13 with error:
```
OSError: [WinError 17] 系统无法将文件移到不同的磁盘驱动器
Error in puccinialin -> maturin -> cargo (Rust toolchain)
```

**Root Cause:**
- Pydantic 2.5.3 requires compiling `pydantic-core` (Rust extension)
- Python 3.13 is too new and lacks pre-built wheels
- Automatic Rust toolchain installation fails on Windows

**Solution:**
The project has been updated to use **Pydantic 2.8.2**, which provides pre-built wheels for Python 3.13. Simply run:
```bash
.\一键安装.bat
```

Or manually update:
```bash
pip install pydantic==2.8.2
```

### Missing Dependencies Error

**Issue:** Import errors for `PIL`, `pytesseract`, or `numpy`

**Solution:**
These dependencies are now included in [requirements.txt](requirements.txt). Install with:
```bash
pip install -r requirements.txt
```

For minimal installation without captcha recognition:
```bash
pip install -r requirements-minimal.txt
```

### Tesseract OCR Not Found

**Issue:** Captcha recognition fails with "tesseract is not installed"

**Solution:**
1. Download Tesseract OCR for Windows:
   - https://github.com/UB-Mannheim/tesseract/wiki
   - Direct link: https://digi.bib.uni-mannheim.de/tesseract/tesseract-ocr-w64-setup-5.3.3.20231005.exe

2. Install to default location: `C:\Program Files\Tesseract-OCR`

3. Ensure "Add to PATH" is checked during installation

4. Verify installation:
   ```bash
   tesseract --version
   ```

**Note:** The application works without Tesseract, but captcha must be entered manually.

### Playwright Browser Installation Fails

**Issue:** `playwright install chromium` fails or times out

**Solution:**
1. Check network connection (downloads ~300MB)
2. Try with proxy if behind firewall:
   ```bash
   set HTTPS_PROXY=http://proxy:port
   playwright install chromium
   ```
3. Manual retry:
   ```bash
   playwright install --force chromium
   ```

### Recommended Python Versions

- **Best:** Python 3.10 or 3.11 (stable, well-tested)
- **Supported:** Python 3.7 - 3.13
- **Not supported:** Python 3.6 and earlier (Pydantic 2.x incompatible)

### Common Installation Errors

| Error | Solution |
|-------|----------|
| `ModuleNotFoundError: No module named 'PyQt5'` | Run `一键安装.bat` or `pip install PyQt5==5.15.10` |
| `playwright._impl._api_types.Error: Executable doesn't exist` | Run `playwright install chromium` |
| Memory error during pip install | Close other applications, try minimal install first |
| Permission denied | Run as Administrator or use virtual environment |

### Using Virtual Environment (Recommended)

```bash
# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
playwright install chromium
```

### Offline Installation

1. Download all wheels from another machine:
   ```bash
   pip download -r requirements.txt -d wheels/
   ```

2. Transfer `wheels/` folder to target machine

3. Install offline:
   ```bash
   pip install --no-index --find-links=wheels/ -r requirements.txt
   ```
