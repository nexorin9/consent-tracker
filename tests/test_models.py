"""测试状态机模型"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.models import ConsentState, ConsentRecord, StateTransition
from datetime import datetime


def test_consent_state_enum():
    """测试状态枚举"""
    assert ConsentState.PENDING.value == "PENDING"
    assert ConsentState.NURSE_RECEIVED.value == "NURSE_RECEIVED"
    assert ConsentState.PATIENT_SIGNED.value == "PATIENT_SIGNED"
    assert ConsentState.ARCHIVED.value == "ARCHIVED"
    print("test_consent_state_enum: PASSED")


def test_consent_record_creation():
    """测试同意书记录创建"""
    record = ConsentRecord(
        record_id="TEST001",
        patient_name="张三",
        form_type="SURGERY",
        current_state=ConsentState.PENDING
    )
    assert record.record_id == "TEST001"
    assert record.patient_name == "张三"
    assert record.current_state == ConsentState.PENDING
    print("test_consent_record_creation: PASSED")


def test_state_transition():
    """测试状态转换"""
    record = ConsentRecord(
        record_id="TEST001",
        patient_name="张三",
        form_type="SURGERY",
        current_state=ConsentState.PENDING
    )

    # 测试有效转换
    result = record.can_transition(ConsentState.NURSE_RECEIVED)
    assert result == True

    # 测试无效转换
    result = record.can_transition(ConsentState.ARCHIVED)
    assert result == False

    print("test_state_transition: PASSED")


def test_state_history():
    """测试状态历史记录"""
    record = ConsentRecord(
        record_id="TEST001",
        patient_name="张三",
        form_type="SURGERY",
        current_state=ConsentState.PENDING
    )

    record.transition_to(ConsentState.NURSE_RECEIVED, "护士李四")
    assert record.current_state == ConsentState.NURSE_RECEIVED
    assert len(record.state_history) == 1
    assert record.state_history[0].from_state == ConsentState.PENDING
    assert record.state_history[0].to_state == ConsentState.NURSE_RECEIVED

    print("test_state_history: PASSED")


if __name__ == "__main__":
    test_consent_state_enum()
    test_consent_record_creation()
    test_state_transition()
    test_state_history()
    print("\n所有测试通过!")
