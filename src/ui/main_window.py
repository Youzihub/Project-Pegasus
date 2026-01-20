"""主窗口"""
from PyQt5.QtWidgets import (
    QMainWindow, QTabWidget, QMenuBar, QMenu,
    QAction, QMessageBox, QWidget
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QIcon
from ui.widgets.info_tab import InfoTab
from ui.widgets.appointment_tab import AppointmentTab
from services.data_service import DataService


class MainWindow(QMainWindow):
    """主窗口类"""

    def __init__(self):
        super().__init__()
        self.data_service = DataService()
        self.init_ui()

    def init_ui(self):
        """初始化UI"""
        # 窗口基本设置
        self.setWindowTitle("预约管理系统")
        self.setGeometry(100, 100, 800, 600)
        self.center_window()

        # 创建Tab控件
        self.tab_widget = QTabWidget()
        self.setCentralWidget(self.tab_widget)

        # 创建并添加Tab
        self.info_tab = InfoTab(self.data_service)
        self.appointment_tab = AppointmentTab(self.data_service)

        self.tab_widget.addTab(self.info_tab, "信息填写")
        self.tab_widget.addTab(self.appointment_tab, "预约管理")

        # 创建菜单栏
        self.create_menu_bar()

        # 创建状态栏
        self.statusBar().showMessage("就绪")

    def center_window(self):
        """窗口居中显示"""
        from PyQt5.QtWidgets import QDesktopWidget
        screen = QDesktopWidget().screenGeometry()
        window = self.geometry()
        x = (screen.width() - window.width()) // 2
        y = (screen.height() - window.height()) // 2
        self.move(x, y)

    def create_menu_bar(self):
        """创建菜单栏"""
        menubar = self.menuBar()

        # 文件菜单
        file_menu = menubar.addMenu("文件")

        exit_action = QAction("退出", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # 帮助菜单
        help_menu = menubar.addMenu("帮助")

        about_action = QAction("关于", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)

    def show_about(self):
        """显示关于对话框"""
        QMessageBox.about(
            self,
            "关于预约管理系统",
            "预约管理系统 v1.0\n\n"
            "这是一个基于PyQt5开发的预约管理工具。\n"
            "功能包括：\n"
            "- 用户信息管理\n"
            "- 预约时间段管理\n"
            "- 数据本地存储"
        )
