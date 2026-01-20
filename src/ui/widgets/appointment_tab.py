"""银行管理Tab - 浏览器控制"""
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QMessageBox, QCheckBox, QGroupBox
)
from PyQt5.QtCore import Qt
from services.browser_service import BrowserService
from utils.constants import BANKS


class AppointmentTab(QWidget):
    """银行管理Tab - 控制浏览器打开银行网站"""

    def __init__(self, data_service):
        super().__init__()
        self.data_service = data_service
        self.browser_service = BrowserService()
        self.bank_checkboxes = {}
        self.init_ui()

    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout()

        # 标题
        title_label = QLabel("银行网站管理")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold; margin-bottom: 10px;")
        layout.addWidget(title_label)

        # 控制按钮区域（顶部）
        button_layout = QHBoxLayout()

        self.open_button = QPushButton("打开页面")
        self.open_button.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                font-size: 14px;
                padding: 10px 20px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        self.open_button.clicked.connect(self.on_open_browsers)

        self.close_button = QPushButton("关闭页面")
        self.close_button.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                font-size: 14px;
                padding: 10px 20px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #da190b;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        self.close_button.clicked.connect(self.on_close_browsers)
        self.close_button.setEnabled(False)

        self.select_all_button = QPushButton("全选")
        self.select_all_button.clicked.connect(self.select_all_banks)

        self.deselect_all_button = QPushButton("全不选")
        self.deselect_all_button.clicked.connect(self.deselect_all_banks)

        button_layout.addWidget(self.open_button)
        button_layout.addWidget(self.close_button)
        button_layout.addSpacing(20)
        button_layout.addWidget(self.select_all_button)
        button_layout.addWidget(self.deselect_all_button)
        button_layout.addStretch()

        layout.addLayout(button_layout)

        # 状态标签
        self.status_label = QLabel("就绪")
        self.status_label.setStyleSheet("color: #666; margin: 10px 0;")
        layout.addWidget(self.status_label)

        # 分隔线
        layout.addWidget(QLabel("─" * 80))

        # 银行选择区域
        bank_group = QGroupBox("选择要打开的银行网站:")
        bank_group.setStyleSheet("""
            QGroupBox {
                font-size: 14px;
                font-weight: bold;
                margin-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)

        bank_layout = QVBoxLayout()

        # 创建银行复选框
        for bank_name, bank_url in BANKS.items():
            checkbox = QCheckBox(bank_name)
            checkbox.setStyleSheet("font-size: 13px; padding: 5px;")
            checkbox.setProperty("url", bank_url)  # 存储URL到属性中
            self.bank_checkboxes[bank_name] = checkbox
            bank_layout.addWidget(checkbox)

        bank_layout.addStretch()
        bank_group.setLayout(bank_layout)
        layout.addWidget(bank_group)

        layout.addStretch()
        self.setLayout(layout)

    def select_all_banks(self):
        """全选所有银行"""
        for checkbox in self.bank_checkboxes.values():
            checkbox.setChecked(True)

    def deselect_all_banks(self):
        """取消选择所有银行"""
        for checkbox in self.bank_checkboxes.values():
            checkbox.setChecked(False)

    def get_selected_banks(self):
        """获取选中的银行"""
        selected = []
        for bank_name, checkbox in self.bank_checkboxes.items():
            if checkbox.isChecked():
                url = checkbox.property("url")
                selected.append((bank_name, url))
        return selected

    def on_open_browsers(self):
        """打开浏览器按钮点击事件"""
        selected_banks = self.get_selected_banks()

        if not selected_banks:
            QMessageBox.warning(self, "提示", "请至少选择一个银行")
            return

        # 确认对话框
        bank_names = "\n".join([f"- {name}" for name, _ in selected_banks])
        reply = QMessageBox.question(
            self,
            "确认打开",
            f"将打开以下 {len(selected_banks)} 个银行网站：\n\n{bank_names}\n\n是否继续？",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.No:
            return

        # 提取URL列表
        urls = [url for _, url in selected_banks]

        # 更新状态
        self.status_label.setText(f"正在打开 {len(urls)} 个浏览器窗口...")
        QMessageBox.information(self, "提示", "浏览器正在打开中，请稍候...\n\n这可能需要几秒钟")

        # 打开浏览器
        try:
            if self.browser_service.open_browsers(urls):
                self.status_label.setText(f"已成功打开 {len(urls)} 个浏览器窗口")
                self.close_button.setEnabled(True)
                QMessageBox.information(
                    self,
                    "成功",
                    f"已成功打开 {len(urls)} 个银行网站！"
                )
            else:
                self.status_label.setText("打开浏览器失败")
                QMessageBox.critical(self, "错误", "打开浏览器失败，请检查Chrome浏览器是否已安装")
        except Exception as e:
            self.status_label.setText(f"错误: {str(e)}")
            QMessageBox.critical(self, "错误", f"打开浏览器时出错：\n{str(e)}")

    def on_close_browsers(self):
        """关闭浏览器按钮点击事件"""
        opened_count = self.browser_service.get_opened_count()

        if opened_count == 0:
            QMessageBox.information(self, "提示", "没有打开的浏览器窗口")
            return

        # 确认对话框
        reply = QMessageBox.question(
            self,
            "确认关闭",
            f"将关闭 {opened_count} 个浏览器窗口，是否继续？",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.No:
            return

        # 关闭浏览器
        self.status_label.setText("正在关闭浏览器窗口...")
        self.browser_service.close_all_browsers()

        self.status_label.setText("已关闭所有浏览器窗口")
        self.close_button.setEnabled(False)

        QMessageBox.information(self, "成功", "已关闭所有浏览器窗口")

    def closeEvent(self, event):
        """窗口关闭事件 - 自动关闭所有浏览器"""
        if self.browser_service.get_opened_count() > 0:
            self.browser_service.close_all_browsers()
        event.accept()
