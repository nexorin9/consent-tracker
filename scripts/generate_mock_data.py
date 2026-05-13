"""模拟数据生成脚本

用于生成测试用同意书流转数据

用法:
    python scripts/generate_mock_data.py [--count N]
"""
import argparse
import json
import random
import sys
import os
from datetime import datetime, timedelta

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.models import ConsentState, ConsentRecord, StateTransition
from src.repository import ConsentRepository


# 模拟患者姓名列表
PATIENT_NAMES = [
    "张伟", "王芳", "李明", "刘洋", "陈静", "杨志强", "赵敏", "黄磊",
    "周琳", "吴建华", "徐鹏", "孙丽", "马超", "朱婷", "胡军", "郭敏",
    "林峰", "何琳", "高远", "罗娜"
]

# 模拟表单类型
FORM_TYPES = ["SURGERY", "ANESTHESIA", "EXAMINATION", "BLOOD_TRANSFUSION", "OTHER"]

# 模拟操作人
OPERATORS = ["护士李四", "护士王五", "医生周七", "护士长刘八", "医生陈九"]


def generate_consent_record(record_id: str, created_days_ago: int = 0) -> ConsentRecord:
    """生成单条同意书记录"""
    patient_name = random.choice(PATIENT_NAMES)
    form_type = random.choice(FORM_TYPES)
    operator = random.choice(OPERATORS)

    # 创建记录
    created_at = datetime.now() - timedelta(days=created_days_ago)

    record = ConsentRecord(
        record_id=record_id,
        patient_name=patient_name,
        form_type=form_type,
        current_state=ConsentState.PENDING,
        operator=operator
    )

    # 决定状态和流转历史
    state_weights = [0.3, 0.25, 0.25, 0.2]  # PENDING, NURSE_RECEIVED, PATIENT_SIGNED, ARCHIVED
    state = random.choices(
        [ConsentState.PENDING, ConsentState.NURSE_RECEIVED, ConsentState.PATIENT_SIGNED, ConsentState.ARCHIVED],
        weights=state_weights
    )[0]

    # 添加状态转换历史
    record.state_history.append(StateTransition(
        from_state=ConsentState.PENDING,
        to_state=ConsentState.PENDING,
        timestamp=created_at,
        operator=operator
    ))

    current_time = created_at

    if state in [ConsentState.NURSE_RECEIVED, ConsentState.PATIENT_SIGNED, ConsentState.ARCHIVED]:
        # 添加 PENDING -> NURSE_RECEIVED
        current_time = current_time + timedelta(hours=random.randint(1, 24))
        record.state_history.append(StateTransition(
            from_state=ConsentState.PENDING,
            to_state=ConsentState.NURSE_RECEIVED,
            timestamp=current_time,
            operator=random.choice(OPERATORS)
        ))

    if state in [ConsentState.PATIENT_SIGNED, ConsentState.ARCHIVED]:
        # 添加 NURSE_RECEIVED -> PATIENT_SIGNED
        current_time = current_time + timedelta(hours=random.randint(1, 48))
        record.state_history.append(StateTransition(
            from_state=ConsentState.NURSE_RECEIVED,
            to_state=ConsentState.PATIENT_SIGNED,
            timestamp=current_time,
            operator=random.choice(OPERATORS)
        ))

    if state == ConsentState.ARCHIVED:
        # 添加 PATIENT_SIGNED -> ARCHIVED
        current_time = current_time + timedelta(hours=random.randint(1, 24))
        record.state_history.append(StateTransition(
            from_state=ConsentState.PATIENT_SIGNED,
            to_state=ConsentState.ARCHIVED,
            timestamp=current_time,
            operator=random.choice(OPERATORS)
        ))

    record.current_state = state
    record.created_at = created_at
    record.updated_at = current_time

    return record


def generate_mock_data(count: int = 20) -> list:
    """生成指定数量的模拟数据"""
    records = []
    base_date = datetime.now() - timedelta(days=30)  # 30天内的数据

    for i in range(count):
        # 随机决定创建时间（0-30天前）
        created_days_ago = random.randint(0, 30)
        created_hours_ago = random.randint(0, 23)

        record_id = f"CR{datetime.now().strftime('%Y%m%d%H%M%S')}{i:03d}"
        record = generate_consent_record(record_id, created_days_ago)
        records.append(record)

    return records


def save_to_repository(records: list, data_file: str = "data/consent_records.json"):
    """保存记录到存储库"""
    repo = ConsentRepository(data_file=data_file)
    repo.clear()  # 清空现有数据

    for record in records:
        repo._records[record.record_id] = record

    repo.save()


def main():
    parser = argparse.ArgumentParser(description="生成模拟同意书数据")
    parser.add_argument("--count", type=int, default=20, help="生成记录数量（默认20）")
    parser.add_argument("--output", type=str, default="data/consent_records.json", help="输出文件路径")

    args = parser.parse_args()

    print(f"正在生成 {args.count} 条模拟同意书记录...")

    records = generate_mock_data(args.count)

    # 保存
    save_to_repository(records, args.output)

    # 统计
    state_counts = {"PENDING": 0, "NURSE_RECEIVED": 0, "PATIENT_SIGNED": 0, "ARCHIVED": 0}
    for record in records:
        state_counts[record.current_state.value] += 1

    print(f"生成完成！已保存到 {args.output}")
    print(f"各状态统计:")
    for state, count in state_counts.items():
        print(f"  {state}: {count}")


if __name__ == "__main__":
    main()
