"""Excel文件处理服务"""
import os
import shutil
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime
try:
    from openpyxl import load_workbook
except ImportError:
    load_workbook = None

from utils.constants import FILES_DIR


class ExcelService:
    """Excel文件上传和解析服务"""

    def __init__(self):
        """初始化服务"""
        self.files_dir = FILES_DIR
        self._ensure_files_dir()

    def _ensure_files_dir(self):
        """确保files目录存在"""
        self.files_dir.mkdir(exist_ok=True)

    def upload_file(self, source_path: str) -> Optional[str]:
        """上传Excel文件到files目录

        Args:
            source_path: 源文件路径

        Returns:
            str: 保存后的文件路径，失败返回None
        """
        try:
            source_file = Path(source_path)

            # 检查文件是否存在
            if not source_file.exists():
                raise FileNotFoundError(f"文件不存在: {source_path}")

            # 检查文件扩展名
            if source_file.suffix.lower() not in ['.xlsx', '.xls']:
                raise ValueError("只支持 .xlsx 或 .xls 格式的Excel文件")

            # 生成新文件名（带时间戳避免重复）
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            new_filename = f"user_data_{timestamp}{source_file.suffix}"
            dest_path = self.files_dir / new_filename

            # 复制文件
            shutil.copy2(source_file, dest_path)

            return str(dest_path)

        except Exception as e:
            print(f"上传文件失败: {e}")
            return None

    def parse_excel(self, file_path: str) -> Optional[List[Dict]]:
        """解析Excel文件内容

        Excel格式要求：
        - 第一行为表头：id, name, IdCard, iphone
        - id列：用户编号（1, 2, 3...）
        - name列：姓名
        - IdCard列：身份证号
        - iphone列：电话号码

        Args:
            file_path: Excel文件路径

        Returns:
            List[Dict]: 用户数据列表，每个字典包含 user_id, name, id_card, phone
        """
        if load_workbook is None:
            raise ImportError("openpyxl未安装，请运行: pip install openpyxl")

        try:
            # 加载工作簿
            workbook = load_workbook(filename=file_path, read_only=True)
            sheet = workbook.active

            # 读取所有行
            rows = list(sheet.iter_rows(values_only=True))

            if len(rows) < 2:
                raise ValueError("Excel文件至少需要包含表头和一行数据")

            # 读取表头
            header = rows[0]

            # 查找列索引（不区分大小写）
            header_lower = [str(h).lower().strip() if h else '' for h in header]

            try:
                id_col = header_lower.index('id')
            except ValueError:
                raise ValueError("未找到 'id' 列")

            try:
                name_col = header_lower.index('name')
            except ValueError:
                raise ValueError("未找到 'name' 列")

            try:
                idcard_col = next(i for i, h in enumerate(header_lower)
                                 if 'idcard' in h or 'id_card' in h)
            except StopIteration:
                raise ValueError("未找到 'IdCard' 列")

            try:
                phone_col = next(i for i, h in enumerate(header_lower)
                                if 'phone' in h or 'iphone' in h)
            except StopIteration:
                raise ValueError("未找到 'iphone' 或 'phone' 列")

            # 解析数据行
            users = []
            for row_num, row in enumerate(rows[1:], start=2):
                # 跳过空行
                if not any(row):
                    continue

                try:
                    # 提取数据
                    user_num = row[id_col]
                    name = row[name_col]
                    id_card = row[idcard_col]
                    phone = row[phone_col]

                    # 转换用户编号
                    if user_num is None:
                        continue

                    # 处理用户编号（支持数字或 "user1" 格式）
                    user_num_str = str(user_num).strip().lower()
                    if user_num_str.startswith('user'):
                        user_num_str = user_num_str.replace('user', '')

                    try:
                        user_id_num = int(float(user_num_str))
                    except (ValueError, TypeError):
                        print(f"警告: 第{row_num}行的id格式不正确: {user_num}")
                        continue

                    # 构建用户数据
                    user_data = {
                        'user_id': f'user{user_id_num}',
                        'user_num': user_id_num,
                        'name': str(name).strip() if name else '',
                        'id_card': str(id_card).strip() if id_card else '',
                        'phone': str(phone).strip() if phone else ''
                    }

                    users.append(user_data)

                except Exception as e:
                    print(f"警告: 第{row_num}行解析失败: {e}")
                    continue

            workbook.close()

            if not users:
                raise ValueError("Excel文件中没有有效的用户数据")

            return users

        except Exception as e:
            print(f"解析Excel失败: {e}")
            raise

    def get_uploaded_files(self) -> List[str]:
        """获取已上传的文件列表"""
        try:
            files = []
            for file_path in self.files_dir.glob("user_data_*.xls*"):
                files.append(str(file_path))
            return sorted(files, reverse=True)  # 按时间倒序
        except Exception as e:
            print(f"获取文件列表失败: {e}")
            return []
