"""常量定义模块"""
from pathlib import Path

# 银行配置 - 纪念币预约页面直达链接
# 注意：测试银行的路径会在运行时自动转换为绝对路径
_BANKS_BASE = {
    "中国工商银行": "https://static.jnb.icbc.com.cn/ICBC/ICBCCOIN/roccentryPC.html",
    "中国农业银行": "https://eapply.abchina.com/coin/coin/Index",
    "中国银行": "https://cmcoins.boc.cn/BOC15_CoinSeller/welcome.html",
    "中国建设银行": "https://sinfo.ccb.com/cn/jnb/mobilev3/subject/index.html",
    "交通银行": "https://apply.95559.com.cn/personbank/commemorativeOrderCoins/index.html#/order",
    "中国邮政储蓄银行": "https://pbank.psbc.com/perbank/commemorativeCoinMake.gate",
    "中国测试": "https://eapply.abchina.com.cn/coin/coin/Index",
}

# 数据文件路径
PROJECT_ROOT = Path(__file__).parent.parent.parent

# 动态生成测试银行路径（使用相对路径）
_TEST_BANKS = {
    "测试银行1-农业银行": PROJECT_ROOT / "测试" / "纪念币预售首页_中国农业银行.html",
    "测试银行2-工商银行": PROJECT_ROOT / "测试" / "纪念币预约工商.html",
    "测试银行3-中国银行": PROJECT_ROOT / "测试" / "中国银行纪念币销售.html",
}

# 将测试银行路径转换为 file:// URL
BANKS = _BANKS_BASE.copy()
for name, path in _TEST_BANKS.items():
    if path.exists():
        BANKS[name] = path.resolve().as_uri()
    else:
        print(f"[警告] 测试文件不存在: {path}")

# 预设用户（可配置数量）
DEFAULT_USER_COUNT = 5

# 浏览器窗口配置
BROWSER_WINDOW_WIDTH = 800
BROWSER_WINDOW_HEIGHT = 600

# 数据文件路径（PROJECT_ROOT 已在上方定义）
DATA_DIR = PROJECT_ROOT / "data"
FILES_DIR = PROJECT_ROOT / "files"  # Excel上传文件存储目录
USER_INFO_FILE = DATA_DIR / "user_info.json"
BANK_SETTINGS_FILE = DATA_DIR / "bank_settings.json"

# 表单填写配置
FORM_FILL_CONFIG = {
    "framework_detection_timeout": 5000,       # 框架检测超时（毫秒）- 优化为5000以提升稳定性
    "form_interactive_timeout": 3000,          # 表单交互就绪超时（毫秒）- 优化为3000
    "field_fill_timeout": 8000,                # 单个字段填写超时（毫秒）- 优化为8000
    "max_attempts_per_strategy": 3,            # 每个策略最大尝试次数 - 优化为3以提升准确率
    "retry_delays": [300, 600, 1000],          # 重试延迟（毫秒）- 优化为[300,600,1000]给框架更多响应时间
    "enable_post_fill_verification": True,     # 是否验证填写结果 - 启用验证以确保99%准确率
    "max_verification_attempts": 3,            # 验证失败重试次数 - 新增配置
    "enable_detailed_logging": True,           # 是否启用详细日志
    "enable_captcha_recognition": True,        # 是否启用验证码自动识别 (需要安装Tesseract-OCR)
    "captcha_retry_count": 2,                  # 验证码识别重试次数
    "save_captcha_debug_images": False,        # 是否保存验证码调试图片（生产环境建议关闭）
}
