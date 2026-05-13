"""测试存储库"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.models import ConsentState, ConsentRecord
from src.repository import ConsentRepository
import tempfile


def test_repository_add_and_find():
    """测试添加和查找记录"""
    with tempfile.NamedTemporaryFile(suffix='.json', delete=False) as f:
        temp_file = f.name

    try:
        repo = ConsentRepository(data_file=temp_file)

        record = ConsentRecord(
            record_id="TEST001",
            patient_name="张三",
            form_type="SURGERY",
            current_state=ConsentState.PENDING
        )
        repo.add(record)

        found = repo.find_by_id("TEST001")
        assert found is not None
        assert found.patient_name == "张三"

        print("test_repository_add_and_find: PASSED")
    finally:
        os.unlink(temp_file)


def test_repository_update_state():
    """测试更新状态"""
    with tempfile.NamedTemporaryFile(suffix='.json', delete=False) as f:
        temp_file = f.name

    try:
        repo = ConsentRepository(data_file=temp_file)

        record = ConsentRecord(
            record_id="TEST001",
            patient_name="张三",
            form_type="SURGERY",
            current_state=ConsentState.PENDING
        )
        repo.add(record)

        updated = repo.update_state("TEST001", ConsentState.NURSE_RECEIVED, "护士李四")
        assert updated is not None
        assert updated.current_state == ConsentState.NURSE_RECEIVED

        print("test_repository_update_state: PASSED")
    finally:
        os.unlink(temp_file)


def test_repository_flow_status():
    """测试流转状态统计"""
    with tempfile.NamedTemporaryFile(suffix='.json', delete=False) as f:
        temp_file = f.name

    try:
        repo = ConsentRepository(data_file=temp_file)

        # 添加不同状态的记录
        for i in range(3):
            record = ConsentRecord(
                record_id=f"TEST{i:03d}",
                patient_name=f"患者{i}",
                form_type="SURGERY",
                current_state=ConsentState.PENDING
            )
            repo.add(record)

        status = repo.get_flow_status()
        assert status["PENDING"] == 3
        assert status["TOTAL"] == 3

        print("test_repository_flow_status: PASSED")
    finally:
        os.unlink(temp_file)


if __name__ == "__main__":
    test_repository_add_and_find()
    test_repository_update_state()
    test_repository_flow_status()
    print("\n所有存储库测试通过!")
