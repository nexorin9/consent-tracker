"""同意书数据持久化存储库"""
import json
import os
from typing import List, Optional, Dict
from datetime import datetime

from .models import ConsentRecord, ConsentState, StateTransition


class ConsentRepository:
    """同意书存储库：内存存储 + JSON 文件持久化"""

    def __init__(self, data_file: str = "data/consent_records.json"):
        self.data_file = data_file
        self._records: Dict[str, ConsentRecord] = {}
        self._load()

    def _load(self) -> None:
        """从 JSON 文件加载数据"""
        if not os.path.exists(self.data_file):
            return

        try:
            with open(self.data_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                for record_data in data:
                    record = ConsentRecord.from_dict(record_data)
                    self._records[record.record_id] = record
        except (json.JSONDecodeError, KeyError) as e:
            # 数据文件损坏时，初始化为空
            self._records = {}

    def save(self) -> None:
        """将所有记录写入 JSON 文件"""
        os.makedirs(os.path.dirname(self.data_file), exist_ok=True)

        records_data = [record.to_dict() for record in self._records.values()]

        with open(self.data_file, "w", encoding="utf-8") as f:
            json.dump(records_data, f, ensure_ascii=False, indent=2)

    def find_by_id(self, record_id: str) -> Optional[ConsentRecord]:
        """根据 record_id 查找记录"""
        return self._records.get(record_id)

    def list_all(self) -> List[ConsentRecord]:
        """列出所有同意书记录"""
        return list(self._records.values())

    def add(self, record: ConsentRecord) -> bool:
        """添加新记录"""
        if record.record_id in self._records:
            return False
        self._records[record.record_id] = record
        self.save()
        return True

    def update_state(
        self,
        record_id: str,
        to_state: ConsentState,
        operator: Optional[str] = None
    ) -> Optional[ConsentRecord]:
        """更新记录状态并记录时间戳"""
        record = self.find_by_id(record_id)
        if not record:
            return None

        if not record.can_transition(to_state):
            return None

        record.transition_to(to_state, operator)
        self.save()
        return record

    def get_flow_status(self) -> Dict[str, int]:
        """返回各状态同意书数量统计"""
        status = {
            "PENDING": 0,
            "NURSE_RECEIVED": 0,
            "PATIENT_SIGNED": 0,
            "ARCHIVED": 0,
            "TOTAL": 0
        }

        for record in self._records.values():
            status[record.current_state.value] += 1
            status["TOTAL"] += 1

        return status

    def delete(self, record_id: str) -> bool:
        """删除记录"""
        if record_id in self._records:
            del self._records[record_id]
            self.save()
            return True
        return False

    def clear(self) -> None:
        """清空所有记录"""
        self._records = {}
        self.save()

    def export_to_csv(self, csv_path: str) -> None:
        """导出所有记录到 CSV 文件"""
        import csv
        records = self.list_all()
        if not records:
            return

        headers = ["record_id", "patient_name", "form_type", "current_state", "created_at", "updated_at", "operator"]
        with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
            for record in records:
                writer.writerow({
                    "record_id": record.record_id,
                    "patient_name": record.patient_name,
                    "form_type": record.form_type,
                    "current_state": record.current_state.value,
                    "created_at": record.created_at.isoformat(),
                    "updated_at": record.updated_at.isoformat(),
                    "operator": record.operator or ""
                })

    def import_from_csv(self, csv_path: str) -> int:
        """从 CSV 批量导入记录，返回导入数量"""
        import csv
        count = 0
        with open(csv_path, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                record_id = f"CR{datetime.now().strftime('%Y%m%d%H%M%S')}{count:03d}"
                record = ConsentRecord(
                    record_id=record_id,
                    patient_name=row["patient_name"],
                    form_type=row.get("form_type", "OTHER"),
                    current_state=ConsentState.PENDING,
                    operator=row.get("operator", "批量导入")
                )
                record.state_history.append(StateTransition(
                    from_state=ConsentState.PENDING,
                    to_state=ConsentState.PENDING,
                    timestamp=datetime.now(),
                    operator="批量导入"
                ))
                self._records[record_id] = record
                count += 1
        if count > 0:
            self.save()
        return count

    def get_history(self, record_id: str) -> Optional[List[StateTransition]]:
        """获取记录的状态变更历史"""
        record = self.find_by_id(record_id)
        if not record:
            return None
        return record.state_history