"""预约数据模型"""
import uuid
from datetime import date, datetime
from pydantic import BaseModel, Field, field_validator


class Appointment(BaseModel):
    """预约模型"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    date: date
    time_slot: str
    name: str = Field(min_length=2, max_length=20)
    phone: str
    purpose: str = Field(default="", max_length=200)
    status: str = Field(default="confirmed", pattern="^(confirmed|cancelled)$")
    created_at: datetime = Field(default_factory=datetime.now)

    @field_validator('time_slot')
    @classmethod
    def validate_time_slot(cls, v: str) -> str:
        """验证时间段格式"""
        from utils.constants import TIME_SLOTS
        if v not in TIME_SLOTS:
            raise ValueError(f'时间段必须是以下之一: {", ".join(TIME_SLOTS)}')
        return v

    @field_validator('date')
    @classmethod
    def validate_date(cls, v: date) -> date:
        """验证预约日期"""
        if v < date.today():
            raise ValueError('预约日期不能早于今天')
        return v

    class Config:
        """Pydantic配置"""
        json_encoders = {
            date: lambda v: v.isoformat(),
            datetime: lambda v: v.isoformat()
        }
