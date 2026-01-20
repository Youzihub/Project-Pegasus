"""表单填写结果数据模型"""
from dataclasses import dataclass, field
from typing import Optional, List
from enum import Enum


class FillStrategy(Enum):
    """填写策略枚举"""
    LABEL_FOR_ATTRIBUTE = "label-for-id"
    LABEL_ADJACENT = "label-adjacent"
    LABEL_PARENT = "label-parent"
    PLACEHOLDER = "placeholder"
    NAME_ATTRIBUTE = "name-attribute"
    JAVASCRIPT_FORCE = "javascript-force"
    POSITIONAL_FALLBACK = "positional-fallback"


class FieldType(Enum):
    """字段类型枚举"""
    NAME = "name"
    PHONE = "phone"
    ID_CARD = "id_card"


@dataclass
class FieldFillResult:
    """单个字段填写结果"""
    field_type: FieldType
    success: bool
    value_set: str
    strategy_used: Optional[FillStrategy] = None
    attempts: int = 0
    error_message: Optional[str] = None
    confidence_score: float = 0.0
    time_taken_ms: int = 0

    def get_field_name_cn(self) -> str:
        """获取字段中文名称"""
        field_names = {
            FieldType.NAME: "姓名",
            FieldType.PHONE: "手机号",
            FieldType.ID_CARD: "证件号"
        }
        return field_names.get(self.field_type, str(self.field_type.value))


@dataclass
class FormFillReport:
    """表单填写报告"""
    page_url: str
    appointment_id: str
    user_name: str
    fields: List[FieldFillResult] = field(default_factory=list)
    overall_success: bool = False
    framework_detected: Optional[str] = None
    total_time_ms: int = 0

    def get_success_count(self) -> int:
        """获取成功填写的字段数量"""
        return sum(1 for f in self.fields if f.success)

    def get_failed_fields(self) -> List[FieldFillResult]:
        """获取失败的字段列表"""
        return [f for f in self.fields if not f.success]

    def get_summary_text(self) -> str:
        """获取摘要文本（用于UI显示）"""
        total = len(self.fields)
        success = self.get_success_count()

        if success == total:
            return f"✓ 填写成功 ({success}/{total})"
        elif success == 0:
            return f"✗ 填写失败 (0/{total})"
        else:
            return f"⚠ 部分成功 ({success}/{total})"

    def get_detailed_message(self) -> str:
        """获取详细消息（用于消息框显示）"""
        lines = []
        lines.append(f"用户: {self.user_name}")
        lines.append(f"页面: {self.page_url}")
        lines.append("")

        for field_result in self.fields:
            field_name = field_result.get_field_name_cn()
            if field_result.success:
                lines.append(f"✓ {field_name}: 填写成功")
            else:
                error = field_result.error_message or "未知错误"
                lines.append(f"✗ {field_name}: 填写失败 ({error})")

        lines.append("")
        lines.append(f"总耗时: {self.total_time_ms}ms")
        if self.framework_detected:
            lines.append(f"框架: {self.framework_detected}")

        return "\n".join(lines)
