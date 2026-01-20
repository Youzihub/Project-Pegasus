# 银行网站管理系统

一个基于 PyQt5 开发的图形化工具，用于管理用户信息并快速打开多个银行网站。

## 功能特性

### Tab 1 - 用户信息管理
- 支持 1-10 个用户配置（默认 5 个）
- 每个用户包含：姓名、身份证号、电话号码
- 快速切换用户进行编辑
- 数据自动保存到本地
- 查看所有用户信息

### Tab 2 - 银行网站管理
- 支持 6 大银行：
  - 中国工商银行
  - 中国农业银行
  - 中国银行
  - 中国建设银行
  - 交通银行
  - 中国邮政储蓄银行
- 内置 4 个测试银行（本地 HTML 文件）：
  - 测试银行1-农业银行
  - 测试银行2-工商银行
  - 测试银行3-中国银行
  - 测试银行4-建设银行
- 复选框选择要打开的银行
- 一键打开多个银行网站（使用 Playwright）
- 浏览器窗口自动平铺排列（800x600）
- 一键关闭所有已打开的浏览器窗口
- 智能表单填写（支持多种前端框架）
- 验证码自动识别（Tesseract OCR）

## 项目结构

```
hello_world_project/
├── src/
│   ├── main.py                           # 应用入口
│   ├── ui/                               # UI层
│   │   ├── main_window.py                # 主窗口
│   │   └── widgets/
│   │       ├── info_tab.py               # 用户信息管理Tab
│   │       └── appointment_tab.py        # 银行管理Tab
│   ├── models/                           # 数据模型层
│   │   ├── user_info.py                  # 用户信息模型
│   │   └── appointment.py                # 预约模型
│   ├── services/                         # 业务逻辑层
│   │   ├── data_service.py               # 数据服务
│   │   ├── playwright_service.py         # Playwright浏览器自动化
│   │   ├── form_fill_orchestrator.py     # 表单填写编排器
│   │   ├── smart_field_locator.py        # 智能字段定位
│   │   ├── captcha_recognizer.py         # 验证码识别服务
│   │   └── excel_service.py              # Excel导入服务
│   └── utils/
│       └── constants.py                  # 常量定义（银行配置）
├── data/                                 # 数据存储目录
│   ├── user_info.json                    # 用户信息数据
│   └── appointments.json                 # 预约记录
├── 测试/                                 # 测试银行HTML文件
│   ├── 纪念币预售首页_中国农业银行.html  # 测试银行1
│   ├── 纪念币预约工商.html                # 测试银行2
│   ├── 中国银行纪念币销售.html            # 测试银行3
│   └── 建设银行纪念币模拟页面.html        # 测试银行4
├── captcha_debug/                        # 验证码调试图片（运行时生成）
├── requirements.txt                      # 项目依赖
├── README.md                             # 项目文档
├── 安装指南.md                           # 详细安装教程
├── test_tesseract.py                     # Tesseract测试脚本
└── test_bank_paths.py                    # 测试银行路径验证脚本
```

## 安装

### 系统要求
- Python 3.7 或更高版本
- Google Chrome 浏览器（必须）
- ChromeDriver（Selenium 需要）
- Windows / macOS / Linux

### 安装步骤

#### 1. 安装 Python 依赖

```bash
pip install -r requirements.txt
```

依赖包包括：
- `PyQt5==5.15.10` - GUI 框架
- `pydantic==2.5.3` - 数据验证
- `email-validator` - 邮箱验证
- `selenium==4.15.2` - 浏览器自动化
- `python-dateutil==2.8.2` - 日期处理

#### 2. 安装 ChromeDriver

**自动安装（推荐）：**
```bash
pip install webdriver-manager
```

然后修改 `src/services/browser_service.py` 中的代码：
```python
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

# 在创建 driver 时使用
driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
```

**手动安装：**
1. 查看 Chrome 版本：chrome://version/
2. 下载对应版本的 ChromeDriver：https://chromedriver.chromium.org/downloads
3. 将 chromedriver.exe 放到系统 PATH 或项目目录

## 使用方法

### 启动应用

```bash
python src/main.py
```

### 用户信息管理（Tab 1）

1. **配置用户数量**
   - 使用"用户数量"调整需要管理的用户数（1-10个）

2. **选择用户**
   - 从下拉框选择"用户1"、"用户2"等
   - 如果用户已有数据，会自动加载

3. **填写信息**
   - 姓名（必填，2-20个字符）
   - 身份证号（必填，18位）
   - 电话号码（必填，手机号或固话）

4. **保存**
   - 点击"保存当前用户"保存当前用户的信息
   - 点击"清空"清除表单
   - 点击"查看所有用户"查看所有已保存的用户列表

### 银行网站管理（Tab 2）

1. **选择银行**
   - 勾选要打开的银行网站
   - 可以使用"全选"/"全不选"快速操作

2. **打开浏览器**
   - 点击"打开页面"按钮
   - 系统会自动打开选中的银行网站
   - 浏览器窗口会自动平铺排列

3. **关闭浏览器**
   - 点击"关闭页面"按钮关闭所有已打开的浏览器窗口
   - 或直接关闭主程序，会自动关闭所有浏览器

## 测试银行配置

项目使用**相对路径**配置测试银行，无需手动修改配置文件。

### 配置文件

在 `src/utils/constants.py` 中：

```python
# 动态生成测试银行路径（使用相对路径）
_TEST_BANKS = {
    "测试银行1-农业银行": PROJECT_ROOT / "测试" / "纪念币预售首页_中国农业银行.html",
    "测试银行2-工商银行": PROJECT_ROOT / "测试" / "纪念币预约工商.html",
    "测试银行3-中国银行": PROJECT_ROOT / "测试" / "中国银行纪念币销售.html",
    "测试银行4-建设银行": PROJECT_ROOT / "测试" / "建设银行纪念币模拟页面.html",
}

# 将测试银行路径转换为 file:// URL
BANKS = _BANKS_BASE.copy()
for name, path in _TEST_BANKS.items():
    if path.exists():
        BANKS[name] = path.resolve().as_uri()
    else:
        print(f"[警告] 测试文件不存在: {path}")
```

### 优势

- ✅ **自动路径转换**：运行时自动将相对路径转换为 `file://` URL
- ✅ **跨平台兼容**：支持 Windows/Linux/Mac
- ✅ **可移植性强**：项目可移动到任何目录，无需修改配置
- ✅ **中文路径支持**：自动处理 URL 编码

### 验证配置

运行验证脚本：

```bash
python test_bank_paths.py
```

## 数据存储

### 数据文件位置
- 用户信息：`data/user_info.json`
- 预约记录：`data/appointments.json`

### 数据格式

**user_info.json**:
```json
{
  "users": [
    {
      "user_id": "user1",
      "name": "张三",
      "id_card": "110101199001011234",
      "phone": "13800138000",
      "created_at": "2025-12-20T10:30:00",
      "updated_at": "2025-12-20T10:30:00"
    }
  ]
}
```

## 技术架构

### 核心技术
- **PyQt5**: 图形界面框架
- **Selenium**: 浏览器自动化控制
- **Pydantic**: 数据验证
- **JSON**: 本地数据持久化

### 浏览器控制

使用 Selenium WebDriver 控制 Google Chrome：
- 自动计算窗口位置（平铺布局）
- 固定窗口大小（800x600）
- 支持同时打开多个窗口
- 统一管理和关闭

### 窗口排列算法

根据选中的银行数量自动计算网格布局：
- 1 个：1行1列
- 2-4 个：2行2列
- 5-6 个：2行3列
- 窗口自动平铺在屏幕上

## 常见问题

### Q: 提示找不到 ChromeDriver？
A: 请确保：
1. 已安装 Google Chrome 浏览器
2. 已安装 ChromeDriver 并配置到 PATH
3. 或使用 `webdriver-manager` 自动管理

### Q: 打开浏览器失败？
A: 检查：
1. Chrome 浏览器是否已正确安装
2. ChromeDriver 版本是否与 Chrome 版本匹配
3. 防火墙是否阻止了浏览器启动

### Q: 如何修改银行列表？
A: 编辑 `src/utils/constants.py` 中的 `BANKS` 字典：
```python
BANKS = {
    "银行名称": "https://银行网址",
    # 添加更多银行...
}
```

### Q: 如何调整浏览器窗口大小？
A: 修改 `src/utils/constants.py`：
```python
BROWSER_WINDOW_WIDTH = 1024  # 宽度
BROWSER_WINDOW_HEIGHT = 768  # 高度
```

### Q: 身份证验证失败？
A: 身份证号必须是 18 位，格式为：17位数字+1位数字或X

### Q: 如何清空所有数据？
A: 删除 `data/user_info.json` 文件，应用会在下次启动时自动创建新文件

## 安全提示

- 本工具仅用于快速访问银行网站，不处理任何敏感的账户信息
- 身份证号和电话号码仅保存在本地，不会上传到任何服务器
- 请妥善保管 `data/` 目录中的数据文件

## 开发者说明

### 添加新银行

在 `src/utils/constants.py` 中添加：
```python
BANKS = {
    "现有银行...": "...",
    "新银行名称": "https://新银行网址",
}
```

### 自定义用户字段

修改 `src/models/user_info.py` 添加新字段，然后更新：
1. `src/ui/widgets/info_tab.py` - 添加输入控件
2. `src/services/data_service.py` - 更新保存逻辑

## 更新日志

### v2.0.0 (2025-12-20)
- 重构为银行网站管理工具
- 简化用户信息（姓名、身份证、电话）
- 添加浏览器自动化功能
- 支持多窗口平铺排列
- 移除预约功能

### v1.0.0 (2025-12-20)
- 初始版本
- 预约管理系统

## 许可证

本项目仅供学习和参考使用。

## 联系方式

如有问题或建议，请通过 GitHub Issues 反馈。
