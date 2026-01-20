"""数据验证器"""
from typing import List, Dict
from services.data_service import DataService


class AppointmentValidator:
    """预约验证器"""

    def __init__(self, data_service: DataService = None):
        """初始化验证器"""
        self.data_service = data_service or DataService()

    def check_availability(self, date_str: str, time_slot: str) -> bool:
        """检查指定日期和时间段是否可预约

        Args:
            date_str: 日期字符串，格式 YYYY-MM-DD
            time_slot: 时间段，如 "09:00-10:00"

        Returns:
            bool: True表示可预约，False表示已被占用
        """
        appointments = self.data_service.get_appointments_by_date(date_str)

        # 检查是否存在相同时间段且状态为confirmed的预约
        for apt in appointments:
            if apt.get('time_slot') == time_slot and apt.get('status') == 'confirmed':
                return False
        return True

    def get_conflicting_appointments(self, date_str: str, time_slot: str) -> List[Dict]:
        """获取冲突的预约列表

        Args:
            date_str: 日期字符串
            time_slot: 时间段

        Returns:
            List[Dict]: 冲突的预约列表
        """
        appointments = self.data_service.get_appointments_by_date(date_str)
        return [
            apt for apt in appointments
            if apt.get('time_slot') == time_slot and apt.get('status') == 'confirmed'
        ]
