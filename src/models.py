"""同意书流转状态机数据模型"""
from enum import Enum
from dataclasses import dataclass, field
from typing import List, Optional
from datetime import datetime


class ConsentState(str, Enum):
    """同意书流转状态枚举"""
    PENDING = "PENDING"           # 待签署
    NURSE_RECEIVED = "NURSE_RECEIVED"  # 护士已收
    PATIENT_SIGNED = "PATIENT_SIGNED"  # 患者已签
    ARCHIVED = "ARCHIVED"          # 归档完成


class FormType(str, Enum):
    """同意书表单类型枚举"""
    SURGERY = "SURGERY"               # 手术知情
    ANESTHESIA = "ANESTHESIA"         # 麻醉知情
    EXAMINATION = "EXAMINATION"       # 检查知情
    BLOOD_TRANSFUSION = "BLOOD_TRANSFUSION"  # 输血知情
    OTHER = "OTHER"                   # 其他


# 合法的状态转换路径
VALID_TRANSITIONS = {
    ConsentState.PENDING: [ConsentState.NURSE_RECEIVED],
    ConsentState.NURSE_RECEIVED: [ConsentState.PATIENT_SIGNED],
    ConsentState.PATIENT_SIGNED: [ConsentState.ARCHIVED],
    ConsentState.ARCHIVED: [],  # 终态
}


@dataclass
class StateTransition:
    """状态转换记录"""
    from_state: Optional[ConsentState]
    to_state: ConsentState
    timestamp: datetime
    operator: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "from_state": self.from_state.value if self.from_state else None,
            "to_state": self.to_state.value,
            "timestamp": self.timestamp.isoformat(),
            "operator": self.operator
        }

    @classmethod
    def from_dict(cls, data: dict) -> "StateTransition":
        from_state = data.get("from_state")
        # 处理初始状态的 from_state 为 None 的情况
        if from_state is None:
            from_state = ConsentState.PENDING  # 或者使用 None 并在后续处理
        else:
            from_state = ConsentState(from_state)
        return cls(
            from_state=from_state,
            to_state=ConsentState(data["to_state"]),
            timestamp=datetime.fromisoformat(data["timestamp"]),
            operator=data.get("operator")
        )


@dataclass
class ConsentRecord:
    """同意书记录"""
    record_id: str
    patient_name: str
    form_type: str
    current_state: ConsentState
    state_history: List[StateTransition] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    operator: Optional[str] = None

    def can_transition(self, to_state: ConsentState) -> bool:
        """验证是否可以从当前状态转换到目标状态"""
        valid_targets = VALID_TRANSITIONS.get(self.current_state, [])
        return to_state in valid_targets

    def transition_to(self, to_state: ConsentState, operator: Optional[str] = None) -> bool:
        """执行状态转换"""
        if not self.can_transition(to_state):
            return False

        transition = StateTransition(
            from_state=self.current_state,
            to_state=to_state,
            timestamp=datetime.now(),
            operator=operator
        )
        self.state_history.append(transition)
        self.current_state = to_state
        self.updated_at = datetime.now()
        return True

    def to_dict(self) -> dict:
        return {
            "record_id": self.record_id,
            "patient_name": self.patient_name,
            "form_type": self.form_type,
            "current_state": self.current_state.value,
            "state_history": [t.to_dict() for t in self.state_history],
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "operator": self.operator
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ConsentRecord":
        record = cls(
            record_id=data["record_id"],
            patient_name=data["patient_name"],
            form_type=data["form_type"],
            current_state=ConsentState(data["current_state"]),
            created_at=datetime.fromisoformat(data["created_at"]),
            updated_at=datetime.fromisoformat(data["updated_at"]),
            operator=data.get("operator")
        )
        record.state_history = [
            StateTransition.from_dict(t) for t in data.get("state_history", [])
        ]
        return record

    def get_state_display_name(self) -> str:
        """获取状态的中文显示名称"""
        display_names = {
            ConsentState.PENDING: "待签署",
            ConsentState.NURSE_RECEIVED: "护士已收",
            ConsentState.PATIENT_SIGNED: "患者已签",
            ConsentState.ARCHIVED: "归档完成"
        }
        return display_names.get(self.current_state, self.current_state.value)