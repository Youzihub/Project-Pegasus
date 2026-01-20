"""预约管理系统 - 主入口"""
import sys
from PyQt5.QtWidgets import QApplication
from ui.main_window import MainWindow


def main():
    """启动PyQt5应用"""
    app = QApplication(sys.argv)
    app.setApplicationName("预约管理系统")

    window = MainWindow()
    window.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
