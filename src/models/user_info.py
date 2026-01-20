"""用户信息数据模型"""
import re
from datetime import datetime
from pydantic import BaseModel, Field, field_validator


class UserInfo(BaseModel):
    """用户信息模型 - 简化版（姓名、身份证、电话）"""
    user_id: str = Field(description="用户ID，如 user1, user2...")
    name: str = Field(min_length=2, max_length=20, description="姓名")
    id_card: str = Field(description="身份证号")
    phone: str = Field(description="电话号码")
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    @field_validator('phone')
    @classmethod
    def validate_phone(cls, v: str) -> str:
        """验证电话号码格式"""
        # 手机号格式: 11位数字，1开头
        mobile_pattern = r'^1[3-9]\d{9}$'
        # 固话格式: 区号-号码
        landline_pattern = r'^\d{3,4}-\d{7,8}$'

        if v and not (re.match(mobile_pattern, v) or re.match(landline_pattern, v)):
            raise ValueError('电话格式不正确，请输入11位手机号或固话（格式：区号-号码）')
        return v

    @field_validator('id_card')
    @classmethod
    def validate_id_card(cls, v: str) -> str:
        """验证身份证号格式"""
        # 身份证号格式: 18位数字或17位数字+X
        id_card_pattern = r'^\d{17}[\dXx]$'

        if v and not re.match(id_card_pattern, v):
            raise ValueError('身份证号格式不正确，应为18位数字或17位数字+X')
        return v

    class Config:
        """Pydantic配置"""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
