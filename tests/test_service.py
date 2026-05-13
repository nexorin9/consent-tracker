"""测试服务层逻辑"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.models import ConsentState
from src.service import ConsentService
from src.repository import ConsentRepository
import tempfile


def test_service_create_consent():
    """测试服务创建同意书"""
    with tempfile.NamedTemporaryFile(suffix='.json', delete=False) as f:
        temp_file = f.name

    try:
        repo = ConsentRepository(data_file=temp_file)
        service = ConsentService(repository=repo)

        record = service.create_consent("张三", "SURGERY", "护士李四")
        assert record is not None
        assert record.patient_name == "张三"
        assert record.current_state == ConsentState.PENDING

        print("test_service_create_consent: PASSED")
    finally:
        os.unlink(temp_file)


def test_service_state_transitions():
    """测试服务状态转换"""
    with tempfile.NamedTemporaryFile(suffix='.json', delete=False) as f:
        temp_file = f.name

    try:
        repo = ConsentRepository(data_file=temp_file)
        service = ConsentService(repository=repo)

        record = service.create_consent("张三", "SURGERY", "护士李四")

        # PENDING -> NURSE_RECEIVED
        result = service.receive_consent(record.record_id, "护士李四")
        assert result is not None
        assert result.current_state == ConsentState.NURSE_RECEIVED

        # NURSE_RECEIVED -> PATIENT_SIGNED
        result = service.sign_consent(record.record_id, "患者王五")
        assert result is not None
        assert result.current_state == ConsentState.PATIENT_SIGNED

        # PATIENT_SIGNED -> ARCHIVED
        result = service.archive_consent(record.record_id, "护士长刘六")
        assert result is not None
        assert result.current_state == ConsentState.ARCHIVED

        print("test_service_state_transitions: PASSED")
    finally:
        os.unlink(temp_file)


if __name__ == "__main__":
    test_service_create_consent()
    test_service_state_transitions()
    print("\n所有服务层测试通过!")
