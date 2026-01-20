"""用户信息管理Tab - 简化版"""
from PyQt5.QtWidgets import (
    QWidget, QFormLayout, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QMessageBox,
    QTableWidget, QTableWidgetItem, QDialog, QHeaderView,
    QLabel, QSpinBox, QGroupBox, QScrollArea, QFileDialog,
    QCheckBox
)
from PyQt5.QtCore import Qt
from datetime import datetime
from pydantic import ValidationError
from models.user_info import UserInfo
from services.data_service import DataService
from services.excel_service import ExcelService
from services.appointment_service import AppointmentService
from services.browser_service import BrowserService
from services.playwright_service import open_bank_pages_sync, auto_fill_all_forms_sync, get_playwright_service
from utils.constants import DEFAULT_USER_COUNT, BANKS


class UserForm(QWidget):
    """单个用户的表单"""

    def __init__(self, user_id: str, user_num: int):
        super().__init__()
        self.user_id = user_id
        self.user_num = user_num
        self.init_ui()

    def init_ui(self):
        """初始化UI"""
        main_layout = QVBoxLayout()

        # 用户信息表单
        form_layout = QFormLayout()

        # 姓名
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("请输入姓名（2-20个字符）")
        form_layout.addRow("姓名 *:", self.name_input)

        # 身份证
        self.id_card_input = QLineEdit()
        self.id_card_input.setPlaceholderText("请输入18位身份证号")
        self.id_card_input.setMaxLength(18)
        form_layout.addRow("身份证 *:", self.id_card_input)

        # 电话
        self.phone_input = QLineEdit()
        self.phone_input.setPlaceholderText("请输入手机号或固话")
        form_layout.addRow("电话 *:", self.phone_input)

        main_layout.addLayout(form_layout)

        # 银行选择区域（美化版）
        bank_group = QGroupBox()
        bank_group.setStyleSheet("""
            QGroupBox {
                border: 1px solid #ddd;
                border-radius: 5px;
                margin-top: 5px;
                padding: 10px;
                background-color: #f9f9f9;
            }
        """)
        bank_group_layout = QVBoxLayout()

        # 标题行
        bank_label_layout = QHBoxLayout()
        bank_title = QLabel("选择预约银行")
        bank_title.setStyleSheet("font-weight: bold; color: #333; font-size: 12px;")
        bank_label_layout.addWidget(bank_title)

        # 全选/全不选按钮
        self.select_all_btn = QPushButton("全选")
        self.select_all_btn.setFixedSize(50, 25)
        self.select_all_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 3px;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        self.select_all_btn.clicked.connect(self.select_all_banks)

        self.deselect_all_btn = QPushButton("全不选")
        self.deselect_all_btn.setFixedSize(50, 25)
        self.deselect_all_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                border: none;
                border-radius: 3px;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #da190b;
            }
        """)
        self.deselect_all_btn.clicked.connect(self.deselect_all_banks)

        bank_label_layout.addWidget(self.select_all_btn)
        bank_label_layout.addWidget(self.deselect_all_btn)
        bank_label_layout.addStretch()

        bank_group_layout.addLayout(bank_label_layout)

        # 银行复选框（3列布局，紧凑美观）
        banks_container = QWidget()
        banks_grid_layout = QVBoxLayout()
        banks_grid_layout.setSpacing(8)

        self.bank_checkboxes = {}
        bank_items = list(BANKS.items())

        # 每行显示3个银行
        for i in range(0, len(bank_items), 3):
            row_layout = QHBoxLayout()
            row_layout.setSpacing(15)

            # 添加最多3个银行到这一行
            for j in range(3):
                if i + j < len(bank_items):
                    bank_name, bank_url = bank_items[i + j]
                    checkbox = QCheckBox(bank_name)
                    checkbox.setProperty("url", bank_url)
                    checkbox.setStyleSheet("""
                        QCheckBox {
                            font-size: 12px;
                            color: #333;
                            spacing: 5px;
                        }
                        QCheckBox::indicator {
                            width: 16px;
                            height: 16px;
                        }
                        QCheckBox::indicator:unchecked {
                            border: 2px solid #ccc;
                            border-radius: 3px;
                            background-color: white;
                        }
                        QCheckBox::indicator:checked {
                            border: 2px solid #4CAF50;
                            border-radius: 3px;
                            background-color: #4CAF50;
                            image: url(none);
                        }
                        QCheckBox:hover {
                            color: #4CAF50;
                        }
                    """)
                    self.bank_checkboxes[bank_name] = checkbox
                    row_layout.addWidget(checkbox)

            row_layout.addStretch()
            banks_grid_layout.addLayout(row_layout)

        banks_container.setLayout(banks_grid_layout)
        bank_group_layout.addWidget(banks_container)

        bank_group.setLayout(bank_group_layout)
        main_layout.addWidget(bank_group)
        self.setLayout(main_layout)

    def get_data(self):
        """获取表单数据"""
        return {
            'user_id': self.user_id,
            'name': self.name_input.text().strip(),
            'id_card': self.id_card_input.text().strip(),
            'phone': self.phone_input.text().strip(),
            'created_at': datetime.now(),
            'updated_at': datetime.now()
        }

    def set_data(self, user_data):
        """设置表单数据"""
        if user_data:
            self.name_input.setText(user_data.get('name', ''))
            self.id_card_input.setText(user_data.get('id_card', ''))
            self.phone_input.setText(user_data.get('phone', ''))
        else:
            self.clear()

    def clear(self):
        """清空表单"""
        self.name_input.clear()
        self.id_card_input.clear()
        self.phone_input.clear()

    def is_empty(self):
        """判断表单是否为空"""
        return not (self.name_input.text().strip() or
                   self.id_card_input.text().strip() or
                   self.phone_input.text().strip())

    def select_all_banks(self):
        """全选所有银行"""
        for checkbox in self.bank_checkboxes.values():
            checkbox.setChecked(True)

    def deselect_all_banks(self):
        """取消选择所有银行"""
        for checkbox in self.bank_checkboxes.values():
            checkbox.setChecked(False)

    def get_selected_banks(self):
        """获取选中的银行列表"""
        selected = []
        for bank_name, checkbox in self.bank_checkboxes.items():
            if checkbox.isChecked():
                url = checkbox.property("url")
                selected.append((bank_name, url))
        return selected


class InfoTab(QWidget):
    """用户信息管理Tab - 多用户同时显示"""

    def __init__(self, data_service: DataService):
        super().__init__()
        self.data_service = data_service
        self.excel_service = ExcelService()
        self.appointment_service = AppointmentService()
        self.browser_service = BrowserService()
        self.current_user_count = DEFAULT_USER_COUNT
        self.user_forms = []
        self.init_ui()
        self.load_all_users()

    def init_ui(self):
        """初始化UI"""
        main_layout = QVBoxLayout()

        # Excel上传区域
        excel_layout = QHBoxLayout()
        excel_layout.addWidget(QLabel("快速导入:"))

        self.upload_excel_button = QPushButton("上传Excel表格")
        self.upload_excel_button.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                font-size: 14px;
                padding: 8px 20px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #0b7dda;
            }
        """)
        self.upload_excel_button.clicked.connect(self.on_upload_excel)
        excel_layout.addWidget(self.upload_excel_button)

        self.download_template_button = QPushButton("下载模板")
        self.download_template_button.clicked.connect(self.on_download_template)
        excel_layout.addWidget(self.download_template_button)

        excel_layout.addStretch()
        main_layout.addLayout(excel_layout)

        # 分隔线
        main_layout.addWidget(QLabel("─" * 80))

        # 顶部配置区域
        config_layout = QHBoxLayout()
        config_layout.addWidget(QLabel("用户数量:"))

        self.user_count_spinbox = QSpinBox()
        self.user_count_spinbox.setRange(1, 10)
        self.user_count_spinbox.setValue(self.current_user_count)
        self.user_count_spinbox.valueChanged.connect(self.on_user_count_changed)
        config_layout.addWidget(self.user_count_spinbox)

        config_layout.addStretch()

        # 按钮区域
        # 开始预约按钮
        self.start_appointment_button = QPushButton("开始预约")
        self.start_appointment_button.setStyleSheet("""
            QPushButton {
                background-color: #FF9800;
                color: white;
                font-size: 14px;
                font-weight: bold;
                padding: 8px 20px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #F57C00;
            }
        """)
        self.start_appointment_button.clicked.connect(self.on_start_appointment)

        # 开始填写按钮
        self.start_fill_button = QPushButton("开始填写")
        self.start_fill_button.setStyleSheet("""
            QPushButton {
                background-color: #9C27B0;
                color: white;
                font-size: 14px;
                font-weight: bold;
                padding: 8px 20px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #7B1FA2;
            }
        """)
        self.start_fill_button.clicked.connect(self.on_start_fill)

        self.save_all_button = QPushButton("保存所有用户")
        self.save_all_button.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                font-size: 14px;
                padding: 8px 20px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        self.save_all_button.clicked.connect(self.on_save_all_clicked)

        self.clear_all_button = QPushButton("清空所有")
        self.clear_all_button.clicked.connect(self.clear_all_forms)

        self.view_button = QPushButton("查看所有用户")
        self.view_button.clicked.connect(self.show_all_users)

        config_layout.addWidget(self.start_appointment_button)
        config_layout.addWidget(self.start_fill_button)
        config_layout.addWidget(self.save_all_button)
        config_layout.addWidget(self.clear_all_button)
        config_layout.addWidget(self.view_button)

        main_layout.addLayout(config_layout)

        # 分隔线
        main_layout.addWidget(QLabel("─" * 80))

        # 创建滚动区域
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        # 用户表单容器
        self.forms_container = QWidget()
        self.forms_layout = QVBoxLayout()

        # 创建初始用户表单
        self.create_user_forms(self.current_user_count)

        self.forms_container.setLayout(self.forms_layout)
        scroll_area.setWidget(self.forms_container)

        main_layout.addWidget(scroll_area)
        self.setLayout(main_layout)

    def create_user_forms(self, count):
        """创建用户表单"""
        # 清空现有表单
        for i in reversed(range(self.forms_layout.count())):
            widget = self.forms_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)

        self.user_forms.clear()

        # 创建新表单
        for i in range(1, count + 1):
            # 创建分组框
            group_box = QGroupBox(f"用户{i}:")
            group_box.setStyleSheet("""
                QGroupBox {
                    font-size: 14px;
                    font-weight: bold;
                    border: 2px solid #ddd;
                    border-radius: 5px;
                    margin-top: 10px;
                    padding-top: 15px;
                }
                QGroupBox::title {
                    subcontrol-origin: margin;
                    left: 10px;
                    padding: 0 5px;
                }
            """)

            # 创建用户表单
            user_form = UserForm(f"user{i}", i)
            self.user_forms.append(user_form)

            # 将表单添加到分组框
            group_layout = QVBoxLayout()
            group_layout.addWidget(user_form)
            group_box.setLayout(group_layout)

            self.forms_layout.addWidget(group_box)

        self.forms_layout.addStretch()

    def on_user_count_changed(self, count):
        """用户数量改变事件"""
        self.current_user_count = count
        self.create_user_forms(count)
        self.load_all_users()

    def load_all_users(self):
        """加载所有用户数据"""
        for user_form in self.user_forms:
            user_data = self.data_service.get_user_by_id(user_form.user_id)
            user_form.set_data(user_data)

    def on_save_all_clicked(self):
        """保存所有用户按钮点击事件"""
        saved_count = 0
        errors = []

        for user_form in self.user_forms:
            # 跳过空表单
            if user_form.is_empty():
                continue

            # 收集表单数据
            user_data = user_form.get_data()

            # 验证必填字段
            if not user_data['name']:
                errors.append(f"用户{user_form.user_num}: 请输入姓名")
                continue

            if not user_data['id_card']:
                errors.append(f"用户{user_form.user_num}: 请输入身份证号")
                continue

            if not user_data['phone']:
                errors.append(f"用户{user_form.user_num}: 请输入电话号码")
                continue

            # 使用Pydantic验证
            try:
                user = UserInfo(**user_data)
            except ValidationError as e:
                error_msgs = []
                for error in e.errors():
                    field = error['loc'][0] if error['loc'] else '未知字段'
                    msg = error['msg']
                    error_msgs.append(f"{field}: {msg}")
                errors.append(f"用户{user_form.user_num}: " + ", ".join(error_msgs))
                continue

            # 保存数据
            user_dict = user.model_dump(mode='json')
            if self.data_service.save_user_info(user_dict):
                saved_count += 1
            else:
                errors.append(f"用户{user_form.user_num}: 保存失败")

        # 显示结果
        if errors:
            QMessageBox.warning(
                self,
                "保存结果",
                f"成功保存 {saved_count} 个用户\n\n错误信息：\n" + "\n".join(errors)
            )
        elif saved_count > 0:
            QMessageBox.information(
                self,
                "成功",
                f"成功保存 {saved_count} 个用户的信息"
            )
        else:
            QMessageBox.information(
                self,
                "提示",
                "没有需要保存的用户信息（所有表单都是空的）"
            )

    def clear_all_forms(self):
        """清空所有表单"""
        reply = QMessageBox.question(
            self,
            "确认清空",
            "确定要清空所有用户表单吗？（不会删除已保存的数据）",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            for user_form in self.user_forms:
                user_form.clear()
            QMessageBox.information(self, "成功", "已清空所有表单")

    def show_all_users(self):
        """显示所有用户信息"""
        users = self.data_service.get_all_users()

        if not users:
            QMessageBox.information(self, "提示", "暂无已保存的用户信息")
            return

        # 获取当前预约记录摘要
        appointment_summary = self.appointment_service.get_appointment_summary()

        # 创建对话框
        dialog = QDialog(self)
        dialog.setWindowTitle("所有用户信息")
        dialog.setGeometry(150, 150, 1000, 500)

        layout = QVBoxLayout()

        # 标题
        title_label = QLabel("用户信息列表")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold; margin-bottom: 10px;")
        layout.addWidget(title_label)

        # 创建表格
        table = QTableWidget()
        table.setColumnCount(7)
        table.setHorizontalHeaderLabels([
            "用户ID", "姓名", "身份证", "电话", "更新时间", "预约状态", "预约银行"
        ])

        # 填充数据
        table.setRowCount(len(users))
        for i, user in enumerate(users):
            user_id = user.get('user_id', '')

            # 基本信息
            table.setItem(i, 0, QTableWidgetItem(user_id))
            table.setItem(i, 1, QTableWidgetItem(user.get('name', '')))
            table.setItem(i, 2, QTableWidgetItem(user.get('id_card', '')))
            table.setItem(i, 3, QTableWidgetItem(user.get('phone', '')))
            table.setItem(i, 4, QTableWidgetItem(
                user.get('updated_at', '')[:19] if user.get('updated_at') else ''
            ))

            # 预约状态
            if user_id in appointment_summary:
                appointment_info = appointment_summary[user_id]
                banks = appointment_info.get('banks', [])

                # 预约状态
                status_item = QTableWidgetItem("已预约")
                status_item.setForeground(Qt.darkGreen)
                table.setItem(i, 5, status_item)

                # 预约的银行列表
                banks_text = ", ".join(banks[:3])  # 最多显示3个
                if len(banks) > 3:
                    banks_text += f" 等{len(banks)}个"
                table.setItem(i, 6, QTableWidgetItem(banks_text))
            else:
                # 未预约
                status_item = QTableWidgetItem("未预约")
                status_item.setForeground(Qt.gray)
                table.setItem(i, 5, status_item)
                table.setItem(i, 6, QTableWidgetItem("-"))

        # 调整列宽
        header = table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)  # 用户ID
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)  # 姓名
        header.setSectionResizeMode(2, QHeaderView.Stretch)            # 身份证
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)  # 电话
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)  # 更新时间
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents)  # 预约状态
        header.setSectionResizeMode(6, QHeaderView.Stretch)            # 预约银行

        # 设置表格样式
        table.setAlternatingRowColors(True)
        table.setStyleSheet("""
            QTableWidget {
                gridline-color: #d0d0d0;
            }
            QTableWidget::item {
                padding: 5px;
            }
        """)

        layout.addWidget(table)

        # 统计信息
        total_users = len(users)
        appointed_users = len(appointment_summary)
        stats_label = QLabel(
            f"总用户数: {total_users}  |  已预约: {appointed_users}  |  未预约: {total_users - appointed_users}"
        )
        stats_label.setStyleSheet("color: #666; margin-top: 10px;")
        layout.addWidget(stats_label)

        # 按钮区域
        button_layout = QHBoxLayout()

        # 刷新按钮
        refresh_button = QPushButton("刷新")
        refresh_button.clicked.connect(lambda: self.refresh_user_table(table, appointment_summary))
        button_layout.addWidget(refresh_button)

        button_layout.addStretch()

        # 关闭按钮
        close_button = QPushButton("关闭")
        close_button.clicked.connect(dialog.close)
        button_layout.addWidget(close_button)

        layout.addLayout(button_layout)

        dialog.setLayout(layout)
        dialog.exec_()

    def refresh_user_table(self, table, appointment_summary):
        """刷新用户表格中的预约状态"""
        # 重新获取预约摘要
        appointment_summary = self.appointment_service.get_appointment_summary()

        # 更新表格中的预约状态列
        for row in range(table.rowCount()):
            user_id = table.item(row, 0).text()

            if user_id in appointment_summary:
                appointment_info = appointment_summary[user_id]
                banks = appointment_info.get('banks', [])

                # 更新状态
                status_item = QTableWidgetItem("已预约")
                status_item.setForeground(Qt.darkGreen)
                table.setItem(row, 5, status_item)

                # 更新银行列表
                banks_text = ", ".join(banks[:3])
                if len(banks) > 3:
                    banks_text += f" 等{len(banks)}个"
                table.setItem(row, 6, QTableWidgetItem(banks_text))
            else:
                status_item = QTableWidgetItem("未预约")
                status_item.setForeground(Qt.gray)
                table.setItem(row, 5, status_item)
                table.setItem(row, 6, QTableWidgetItem("-"))

    def on_upload_excel(self):
        """上传Excel按钮点击事件"""
        # 打开文件选择对话框
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择Excel文件",
            "",
            "Excel文件 (*.xlsx *.xls)"
        )

        if not file_path:
            return

        try:
            # 上传文件到files目录
            saved_path = self.excel_service.upload_file(file_path)
            if not saved_path:
                QMessageBox.critical(self, "错误", "文件上传失败")
                return

            # 解析Excel文件
            users_data = self.excel_service.parse_excel(saved_path)

            if not users_data:
                QMessageBox.warning(self, "警告", "Excel文件中没有有效数据")
                return

            # 确认导入
            reply = QMessageBox.question(
                self,
                "确认导入",
                f"Excel文件解析成功，共找到 {len(users_data)} 个用户\n\n是否导入到表单中？",
                QMessageBox.Yes | QMessageBox.No
            )

            if reply == QMessageBox.No:
                return

            # 根据Excel中的用户数量调整表单数量
            max_user_num = max(u['user_num'] for u in users_data)
            if max_user_num > self.current_user_count:
                self.user_count_spinbox.setValue(max_user_num)

            # 填充数据到表单并自动保存
            saved_count = 0
            for user_data in users_data:
                user_num = user_data['user_num']

                # 查找对应的表单（user_num从1开始，索引从0开始）
                if 1 <= user_num <= len(self.user_forms):
                    user_form = self.user_forms[user_num - 1]
                    user_form.name_input.setText(user_data['name'])
                    user_form.id_card_input.setText(user_data['id_card'])
                    user_form.phone_input.setText(user_data['phone'])

                    # 自动保存到数据库
                    try:
                        from models.user_info import UserInfo
                        save_data = {
                            'user_id': user_data['user_id'],
                            'name': user_data['name'],
                            'id_card': user_data['id_card'],
                            'phone': user_data['phone'],
                            'created_at': datetime.now(),
                            'updated_at': datetime.now()
                        }
                        user = UserInfo(**save_data)
                        user_dict = user.model_dump(mode='json')
                        if self.data_service.save_user_info(user_dict):
                            saved_count += 1
                    except Exception as e:
                        print(f"自动保存用户{user_num}失败: {e}")

            QMessageBox.information(
                self,
                "成功",
                f"成功导入并保存 {saved_count}/{len(users_data)} 个用户\n\n数据已自动保存到数据库"
            )

        except Exception as e:
            QMessageBox.critical(
                self,
                "错误",
                f"导入Excel失败：\n{str(e)}\n\n请检查Excel文件格式是否正确"
            )

    def on_download_template(self):
        """下载Excel模板"""
        try:
            from openpyxl import Workbook

            # 创建工作簿
            wb = Workbook()
            ws = wb.active
            ws.title = "用户信息"

            # 写入表头
            ws.append(['id', 'name', 'IdCard', 'iphone'])

            # 写入示例数据
            ws.append([1, '张三', '110101199001011234', '13800138000'])
            ws.append([2, '李四', '110101199002021234', '13900139000'])
            ws.append([3, '王五', '110101199003031234', '13700137000'])

            # 设置列宽
            ws.column_dimensions['A'].width = 10
            ws.column_dimensions['B'].width = 15
            ws.column_dimensions['C'].width = 20
            ws.column_dimensions['D'].width = 15

            # 保存文件对话框
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "保存Excel模板",
                "用户信息模板.xlsx",
                "Excel文件 (*.xlsx)"
            )

            if file_path:
                wb.save(file_path)
                QMessageBox.information(
                    self,
                    "成功",
                    f"Excel模板已保存到：\n{file_path}\n\n表头说明：\n"
                    "- id: 用户编号（1, 2, 3...）\n"
                    "- name: 姓名\n"
                    "- IdCard: 身份证号（18位）\n"
                    "- iphone: 电话号码"
                )

        except ImportError:
            QMessageBox.warning(
                self,
                "提示",
                "需要安装 openpyxl 库才能下载模板\n\n请运行: pip install openpyxl"
            )
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存模板失败：\n{str(e)}")

    def on_start_appointment(self):
        """开始预约按钮点击事件 - 使用Playwright"""
        # 收集所有用户的预约信息
        appointment_data = []

        for user_form in self.user_forms:
            # 获取用户信息
            user_name = user_form.name_input.text().strip()
            user_phone = user_form.phone_input.text().strip()
            user_id_card = user_form.id_card_input.text().strip()

            # 跳过空用户
            if not user_name:
                continue

            # 获取用户选中的银行
            selected_banks = user_form.get_selected_banks()

            if selected_banks:
                appointment_data.append({
                    'user_id': user_form.user_id,
                    'user_num': user_form.user_num,
                    'user_name': user_name,
                    'user_phone': user_phone,
                    'user_id_card': user_id_card,
                    'banks': selected_banks
                })

        # 检查是否有预约
        if not appointment_data:
            QMessageBox.warning(
                self,
                "提示",
                "请先填写用户信息并选择要预约的银行"
            )
            return

        # 统计信息
        total_banks = sum(len(item['banks']) for item in appointment_data)
        summary_text = "\n".join([
            f"• {item['user_name']} ({len(item['banks'])}个银行)"
            for item in appointment_data
        ])

        # 确认对话框
        reply = QMessageBox.question(
            self,
            "确认开始预约",
            f"将为以下 {len(appointment_data)} 个用户打开共 {total_banks} 个银行窗口：\n\n{summary_text}\n\n是否继续？",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.No:
            return

        # 清空之前的预约记录
        self.appointment_service.clear_current_appointments()

        # 使用Playwright服务计算窗口位置
        playwright_service = get_playwright_service()
        positions = playwright_service.calculate_window_positions(total_banks)
        position_index = 0

        # 准备Playwright格式的预约列表
        playwright_appointments = []

        # 遍历用户，准备预约数据并创建预约记录
        try:
            for user_item in appointment_data:
                user_id = user_item['user_id']
                user_name = user_item['user_name']
                user_phone = user_item['user_phone']
                user_id_card = user_item['user_id_card']
                banks = user_item['banks']

                for bank_name, bank_url in banks:
                    # 获取窗口位置
                    pos = positions[position_index]
                    position_index += 1

                    # 创建预约记录
                    appointment = self.appointment_service.create_appointment(
                        user_id=user_id,
                        user_name=user_name,
                        bank_name=bank_name,
                        bank_url=bank_url,
                        window_position=pos
                    )

                    # 添加用户完整信息到预约记录,用于后续自动填写
                    appointment['user_phone'] = user_phone
                    appointment['user_id_card'] = user_id_card

                    playwright_appointments.append(appointment)

            # 使用Playwright打开所有页面
            QMessageBox.information(self, "提示", f"正在打开 {total_banks} 个浏览器窗口,请稍候...")

            success = open_bank_pages_sync(playwright_appointments)

            if success:
                # 保存预约记录到文件
                self.appointment_service.save_all_appointments()

                # 显示成功消息
                QMessageBox.information(
                    self,
                    "成功",
                    f"预约成功！\n\n已为 {len(appointment_data)} 个用户打开 {total_banks} 个银行窗口\n\n预约记录已保存\n\n可点击\"开始填写\"按钮自动填写表单"
                )
            else:
                QMessageBox.critical(self, "错误", "打开浏览器窗口失败")

        except Exception as e:
            QMessageBox.critical(
                self,
                "错误",
                f"预约过程出错：\n{str(e)}"
            )

    def on_start_fill(self):
        """开始填写按钮点击事件 - 自动填写所有表单"""
        # 检查是否有打开的页面
        playwright_service = get_playwright_service()
        page_count = playwright_service.get_opened_count()

        if page_count == 0:
            QMessageBox.warning(
                self,
                "提示",
                "没有打开的预约页面\n\n请先点击\"开始预约\"按钮打开银行页面"
            )
            return

        # 确认对话框
        reply = QMessageBox.question(
            self,
            "确认开始填写",
            f"将自动填写所有 {page_count} 个已打开的银行预约表单\n\n是否继续？",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.No:
            return

        try:
            QMessageBox.information(self, "提示", "正在自动填写表单,请稍候...")

            # 调用Playwright服务自动填写（返回FormFillReport对象）
            results = auto_fill_all_forms_sync()

            # 统计结果
            total = len(results)
            success_count = sum(1 for report in results.values() if report.overall_success)
            failed_count = total - success_count

            # 构建详细消息
            message_lines = []
            message_lines.append(f"总计: {total} | 成功: {success_count} | 失败: {failed_count}")
            message_lines.append("")

            # 添加每个表单的详细结果
            for appointment_id, report in results.items():
                if report.overall_success:
                    message_lines.append(f"✓ {report.user_name}: 填写成功")
                else:
                    # 显示失败字段
                    failed_fields = report.get_failed_fields()
                    if failed_fields:
                        failed_names = "、".join([f.get_field_name_cn() for f in failed_fields])
                        error_msg = failed_fields[0].error_message if failed_fields else "未知错误"
                        message_lines.append(f"✗ {report.user_name}: {failed_names}填写失败 ({error_msg})")
                    else:
                        message_lines.append(f"✗ {report.user_name}: 填写失败")

            message_text = "\n".join(message_lines)

            # 显示结果
            if failed_count == 0:
                QMessageBox.information(
                    self,
                    "成功",
                    f"表单填写完成！\n\n{message_text}"
                )
            else:
                QMessageBox.warning(
                    self,
                    "部分成功" if success_count > 0 else "失败",
                    f"表单填写完成\n\n{message_text}"
                )

        except Exception as e:
            QMessageBox.critical(
                self,
                "错误",
                f"自动填写出错：\n{str(e)}"
            )
