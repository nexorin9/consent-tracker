"""CLI 命令实现"""
import sys
import os
import json
import csv
from datetime import datetime
from typing import Optional

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.models import ConsentState
from src.repository import ConsentRepository
from src.ocr_processor import process_image_bytes


class CLICommands:
    """CLI 命令类"""

    def __init__(self):
        self.repository = ConsentRepository()

    def create(self, patient_name: str, form_type: str, operator: Optional[str] = None) -> dict:
        """创建新同意书记录"""
        record_id = f"CR{datetime.now().strftime('%Y%m%d%H%M%S')}"

        from src.models import ConsentRecord, StateTransition
        record = ConsentRecord(
            record_id=record_id,
            patient_name=patient_name,
            form_type=form_type,
            current_state=ConsentState.PENDING,
            operator=operator
        )
        record.state_history.append(StateTransition(
            from_state=ConsentState.PENDING,
            to_state=ConsentState.PENDING,
            timestamp=datetime.now(),
            operator=operator
        ))

        self.repository.add(record)

        return {
            "success": True,
            "message": f"同意书创建成功: {record_id}",
            "record_id": record_id
        }

    def list_records(self, state: Optional[str] = None) -> list:
        """列出所有记录"""
        records = self.repository.list_all()

        if state:
            state_enum = ConsentState(state)
            records = [r for r in records if r.current_state == state_enum]

        return [
            {
                "record_id": r.record_id,
                "patient_name": r.patient_name,
                "form_type": r.form_type,
                "current_state": r.current_state.value,
                "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S")
            }
            for r in records
        ]

    def status(self, record_id: str) -> Optional[dict]:
        """查看单个记录状态"""
        record = self.repository.find_by_id(record_id)
        if not record:
            return None

        return {
            "record_id": record.record_id,
            "patient_name": record.patient_name,
            "form_type": record.form_type,
            "current_state": record.current_state.value,
            "state_display": record.get_state_display_name(),
            "created_at": record.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            "updated_at": record.updated_at.strftime("%Y-%m-%d %H:%M:%S"),
            "operator": record.operator
        }

    def next_state(self, record_id: str, operator: Optional[str] = None) -> Optional[dict]:
        """推进到下一状态"""
        record = self.repository.find_by_id(record_id)
        if not record:
            return None

        current = record.current_state

        # 根据当前状态确定下一状态
        if current == ConsentState.PENDING:
            result = self.repository.update_state(record_id, ConsentState.NURSE_RECEIVED, operator)
        elif current == ConsentState.NURSE_RECEIVED:
            result = self.repository.update_state(record_id, ConsentState.PATIENT_SIGNED, operator)
        elif current == ConsentState.PATIENT_SIGNED:
            result = self.repository.update_state(record_id, ConsentState.ARCHIVED, operator)
        else:
            return {"success": False, "message": "已是终态，无法继续推进"}

        if result:
            return {
                "success": True,
                "message": f"状态已从 {current.value} 推进到 {result.current_state.value}",
                "record_id": record_id,
                "new_state": result.current_state.value
            }
        return {"success": False, "message": "状态转换失败"}

    def stats(self) -> dict:
        """显示各状态统计"""
        return self.repository.get_flow_status()

    def batch_create(self, csv_path: str) -> dict:
        """批量导入同意书"""
        if not os.path.exists(csv_path):
            return {"success": False, "message": f"CSV 文件不存在: {csv_path}"}

        count = self.repository.import_from_csv(csv_path)
        return {
            "success": True,
            "message": f"成功导入 {count} 条记录",
            "count": count
        }

    def export(self, csv_path: str) -> dict:
        """导出记录到 CSV"""
        self.repository.export_to_csv(csv_path)
        return {
            "success": True,
            "message": f"已导出到 {csv_path}"
        }

    def history(self, record_id: str) -> Optional[list]:
        """查看状态变更历史"""
        history = self.repository.get_history(record_id)
        if not history:
            return None

        return [
            {
                "from_state": h.from_state.value if h.from_state else None,
                "to_state": h.to_state.value,
                "timestamp": h.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                "operator": h.operator
            }
            for h in history
        ]

    def ocr(self, image_path: str) -> dict:
        """对本地图片做 OCR 识别"""
        if not os.path.exists(image_path):
            return {"success": False, "message": f"图片文件不存在: {image_path}"}

        with open(image_path, "rb") as f:
            image_bytes = f.read()

        result = process_image_bytes(image_bytes)

        return {
            "success": True,
            "extracted_fields": result.extracted_fields,
            "confidence": result.confidence,
            "raw_text": result.raw_text[:200] if result.raw_text else ""
        }


def print_json(data: dict) -> None:
    """打印 JSON 格式化结果"""
    print(json.dumps(data, ensure_ascii=False, indent=2))


def print_table(headers: list, rows: list) -> None:
    """打印表格"""
    col_widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            col_widths[i] = max(col_widths[i], len(str(cell)))

    # 打印表头
    header_line = " | ".join(h.ljust(w) for h, w in zip(headers, col_widths))
    print(header_line)
    print("-" * len(header_line))

    # 打印数据行
    for row in rows:
        line = " | ".join(str(cell).ljust(w) for cell, w in zip(row, col_widths))
        print(line)