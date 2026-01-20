"""预约记录服务 - 管理用户-窗口-银行的映射关系"""
import json
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime
from utils.constants import DATA_DIR


class AppointmentService:
    """预约记录服务 - 追踪用户打开的银行窗口"""

    def __init__(self):
        """初始化服务"""
        self.data_dir = DATA_DIR
        self.appointments_file = self.data_dir / "appointments.json"
        self._ensure_data_file()
        self.current_appointments = []  # 当前会话的预约记录

    def _ensure_data_file(self):
        """确保数据文件存在"""
        self.data_dir.mkdir(exist_ok=True)
        if not self.appointments_file.exists():
            self._write_json({"appointments": []})

    def _read_json(self) -> Dict:
        """读取JSON文件"""
        try:
            with open(self.appointments_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"读取预约文件失败: {e}")
            return {"appointments": []}

    def _write_json(self, data: Dict) -> bool:
        """写入JSON文件"""
        try:
            with open(self.appointments_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2, default=str)
            return True
        except Exception as e:
            print(f"写入预约文件失败: {e}")
            return False

    def create_appointment(self, user_id: str, user_name: str, bank_name: str,
                          bank_url: str, window_position: Dict) -> Dict:
        """创建预约记录

        Args:
            user_id: 用户ID（如 user1）
            user_name: 用户姓名
            bank_name: 银行名称
            bank_url: 银行URL
            window_position: 窗口位置信息 {x, y, width, height}

        Returns:
            Dict: 预约记录
        """
        appointment = {
            "appointment_id": f"{user_id}_{bank_name}_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "user_id": user_id,
            "user_name": user_name,
            "bank_name": bank_name,
            "bank_url": bank_url,
            "window_position": window_position,
            "created_at": datetime.now().isoformat(),
            "status": "active"  # active, completed, cancelled
        }

        # 添加到当前会话记录
        self.current_appointments.append(appointment)

        return appointment

    def save_all_appointments(self) -> bool:
        """保存所有当前会话的预约记录到文件"""
        if not self.current_appointments:
            return True

        try:
            data = self._read_json()
            data['appointments'].extend(self.current_appointments)
            return self._write_json(data)
        except Exception as e:
            print(f"保存预约记录失败: {e}")
            return False

    def get_current_appointments(self) -> List[Dict]:
        """获取当前会话的预约记录"""
        return self.current_appointments.copy()

    def get_appointments_by_user(self, user_id: str) -> List[Dict]:
        """获取指定用户的当前预约"""
        return [apt for apt in self.current_appointments if apt['user_id'] == user_id]

    def clear_current_appointments(self):
        """清空当前会话的预约记录"""
        self.current_appointments.clear()

    def get_all_appointments(self) -> List[Dict]:
        """获取所有历史预约记录"""
        data = self._read_json()
        return data.get('appointments', [])

    def get_appointment_summary(self) -> Dict:
        """获取当前预约摘要"""
        summary = {}
        for apt in self.current_appointments:
            user_id = apt['user_id']
            if user_id not in summary:
                summary[user_id] = {
                    'user_name': apt['user_name'],
                    'banks': []
                }
            summary[user_id]['banks'].append(apt['bank_name'])
        return summary
