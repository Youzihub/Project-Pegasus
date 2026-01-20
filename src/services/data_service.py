"""数据持久化服务"""
import json
from pathlib import Path
from typing import List, Dict, Optional
from utils.constants import DATA_DIR, USER_INFO_FILE


class DataService:
    """数据服务类，负责JSON文件的读写操作"""

    def __init__(self):
        """初始化数据服务"""
        self.data_dir = DATA_DIR
        self.user_info_file = USER_INFO_FILE
        self._ensure_data_files()

    def _ensure_data_files(self):
        """确保数据目录和文件存在"""
        # 创建数据目录
        self.data_dir.mkdir(exist_ok=True)

        # 创建用户信息文件
        if not self.user_info_file.exists():
            self._write_json(self.user_info_file, {"users": []})

    def _read_json(self, file_path: Path) -> Dict:
        """读取JSON文件"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"读取文件失败: {file_path}, 错误: {e}")
            return {}

    def _write_json(self, file_path: Path, data: Dict) -> bool:
        """写入JSON文件（带备份功能）"""
        try:
            # 备份现有文件
            if file_path.exists():
                backup_path = file_path.with_suffix('.json.bak')
                import shutil
                shutil.copy2(file_path, backup_path)

            # 写入新数据
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2, default=str)
            return True
        except Exception as e:
            print(f"写入文件失败: {file_path}, 错误: {e}")
            return False

    # ========== 用户信息相关方法 ==========

    def save_user_info(self, user_dict: Dict) -> bool:
        """保存用户信息（支持新增和更新）"""
        data = self._read_json(self.user_info_file)

        # 检查是否已存在（通过user_id）
        existing_index = None
        for i, u in enumerate(data.get('users', [])):
            if u.get('user_id') == user_dict.get('user_id'):
                existing_index = i
                break

        # 更新或新增
        if existing_index is not None:
            data['users'][existing_index] = user_dict
        else:
            if 'users' not in data:
                data['users'] = []
            data['users'].append(user_dict)

        return self._write_json(self.user_info_file, data)

    def get_all_users(self) -> List[Dict]:
        """获取所有用户信息"""
        data = self._read_json(self.user_info_file)
        return data.get('users', [])

    def get_user_by_id(self, user_id: str) -> Optional[Dict]:
        """根据用户ID查询用户"""
        users = self.get_all_users()
        for user in users:
            if user.get('user_id') == user_id:
                return user
        return None

    def get_user_by_phone(self, phone: str) -> Optional[Dict]:
        """根据电话号码查询用户"""
        users = self.get_all_users()
        for user in users:
            if user.get('phone') == phone:
                return user
        return None

