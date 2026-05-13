"""同意书流转业务逻辑层 - 协调 OCR、存储库和状态机"""
import io
import os
import logging
from typing import Optional, List
from datetime import datetime

from PIL import Image

from .models import ConsentRecord, ConsentState, StateTransition
from .repository import ConsentRepository
from .ocr_processor import OCRProcessor, OCRResult, process_image_bytes

# 配置日志
logger = logging.getLogger(__name__)


class ConsentService:
    """同意书流转服务"""

    def __init__(self, repository: Optional[ConsentRepository] = None):
        self.repository = repository or ConsentRepository()
        self.ocr_processor = OCRProcessor()
        # 加载操作人白名单
        whitelist = os.getenv("OPERATOR_WHITELIST", "")
        self.operator_whitelist = set(w.strip() for w in whitelist.split(",") if w.strip()) if whitelist else set()

    def _check_operator(self, operator: Optional[str]) -> bool:
        """
        检查操作人是否在白名单中

        Args:
            operator: 操作人

        Returns:
            True 表示在白名单中（允许），False 表示不在白名单
        """
        if not self.operator_whitelist:
            # 白名单为空，不限制
            return True
        if not operator:
            # 无操作人，不在白名单
            return False
        return operator in self.operator_whitelist

    def _audit_operator(self, operator: Optional[str], action: str, record_id: str):
        """记录操作人审计日志"""
        if self.operator_whitelist and not self._check_operator(operator):
            logger.warning(f"[AUDIT] 操作人不在白名单 | 操作人: {operator} | 操作: {action} | 记录: {record_id}")
        elif operator:
            logger.info(f"[AUDIT] 操作人: {operator} | 操作: {action} | 记录: {record_id}")

    def create_consent(
        self,
        patient_name: str,
        form_type: str,
        operator: Optional[str] = None
    ) -> ConsentRecord:
        """
        新建同意书记录，初始状态 PENDING

        Args:
            patient_name: 患者姓名
            form_type: 表单类型
            operator: 操作人

        Returns:
            新建的 ConsentRecord
        """
        # 生成记录 ID
        record_id = f"CR{datetime.now().strftime('%Y%m%d%H%M%S')}"

        # 创建记录
        record = ConsentRecord(
            record_id=record_id,
            patient_name=patient_name,
            form_type=form_type,
            current_state=ConsentState.PENDING,
            operator=operator
        )

        # 添加初始状态转换记录
        record.state_history.append(StateTransition(
            from_state=ConsentState.PENDING,
            to_state=ConsentState.PENDING,
            timestamp=datetime.now(),
            operator=operator
        ))

        # 保存
        self.repository.add(record)
        self._audit_operator(operator, "create", record_id)
        return record

    def receive_consent(
        self,
        record_id: str,
        operator: Optional[str] = None
    ) -> Optional[ConsentRecord]:
        """
        护士确认收到，状态 PENDING → NURSE_RECEIVED

        Args:
            record_id: 记录ID
            operator: 操作人

        Returns:
            更新后的记录，失败返回 None
        """
        self._audit_operator(operator, "receive", record_id)
        return self.repository.update_state(
            record_id,
            ConsentState.NURSE_RECEIVED,
            operator
        )

    def sign_consent(
        self,
        record_id: str,
        operator: Optional[str] = None
    ) -> Optional[ConsentRecord]:
        """
        患者签字后调用，状态 NURSE_RECEIVED → PATIENT_SIGNED

        Args:
            record_id: 记录ID
            operator: 操作人

        Returns:
            更新后的记录，失败返回 None
        """
        self._audit_operator(operator, "sign", record_id)
        return self.repository.update_state(
            record_id,
            ConsentState.PATIENT_SIGNED,
            operator
        )

    def archive_consent(
        self,
        record_id: str,
        operator: Optional[str] = None
    ) -> Optional[ConsentRecord]:
        """
        归档，状态 PATIENT_SIGNED → ARCHIVED

        Args:
            record_id: 记录ID
            operator: 操作人

        Returns:
            更新后的记录，失败返回 None
        """
        self._audit_operator(operator, "archive", record_id)
        return self.repository.update_state(
            record_id,
            ConsentState.ARCHIVED,
            operator
        )

    def upload_image(
        self,
        record_id: str,
        image_bytes: bytes
    ) -> Optional[OCRResult]:
        """
        接收图片，调用 OCR 提取字段并关联记录

        Args:
            record_id: 记录ID
            image_bytes: 图片字节数据

        Returns:
            OCR 识别结果，失败返回 None
        """
        record = self.repository.find_by_id(record_id)
        if not record:
            return None

        # 处理图片
        result = process_image_bytes(image_bytes)

        # 如果 OCR 提取到患者姓名且与记录匹配，可以做校验
        extracted_name = result.extracted_fields.get("patient_name", "").strip()
        if extracted_name and extracted_name != record.patient_name:
            # 姓名不匹配，但仍然允许（可能是 OCR 识别误差）
            pass

        return result

    def get_consent_history(self, record_id: str) -> Optional[List[StateTransition]]:
        """
        获取状态变更历史

        Args:
            record_id: 记录ID

        Returns:
            状态转换历史列表
        """
        record = self.repository.find_by_id(record_id)
        if not record:
            return None
        return record.state_history

    def get_consent(self, record_id: str) -> Optional[ConsentRecord]:
        """获取单个同意书记录"""
        return self.repository.find_by_id(record_id)

    def list_consents(
        self,
        state: Optional[ConsentState] = None,
        page: int = 1,
        page_size: int = 20,
        search: Optional[str] = None,
        form_type: Optional[str] = None
    ) -> List[ConsentRecord]:
        """列出所有同意书，支持分页、状态过滤、表单类型过滤和搜索"""
        records = self.repository.list_all()

        # 状态过滤
        if state:
            records = [r for r in records if r.current_state == state]

        # 表单类型过滤
        if form_type:
            records = [r for r in records if r.form_type == form_type]

        # 患者姓名搜索
        if search:
            search_lower = search.lower()
            records = [r for r in records if search_lower in r.patient_name.lower()]

        # 分页
        start = (page - 1) * page_size
        end = start + page_size
        return records[start:end]

    def get_flow_status(self) -> dict:
        """获取流转状态统计"""
        return self.repository.get_flow_status()

    def check_overdue(self, record_id: str) -> dict:
        """
        检查记录是否逾期

        Args:
            record_id: 记录ID

        Returns:
            dict 包含 is_overdue, overdue_hours, threshold_hours
        """
        record = self.repository.find_by_id(record_id)
        if not record:
            return {"is_overdue": False}

        # 各状态逾期阈值（小时）
        thresholds = {
            ConsentState.PENDING: 48,
            ConsentState.NURSE_RECEIVED: 24,
            ConsentState.PATIENT_SIGNED: 24,
            ConsentState.ARCHIVED: 0
        }

        threshold = thresholds.get(record.current_state, 0)
        if threshold == 0:
            return {"is_overdue": False, "threshold_hours": 0}

        # 计算在当前状态停留的时间
        last_transition = None
        for transition in reversed(record.state_history):
            if transition.to_state == record.current_state:
                last_transition = transition
                break

        if not last_transition:
            return {"is_overdue": False, "threshold_hours": threshold}

        now = datetime.now()
        elapsed = (now - last_transition.timestamp).total_seconds() / 3600

        return {
            "is_overdue": elapsed > threshold,
            "elapsed_hours": round(elapsed, 1),
            "threshold_hours": threshold
        }

    def get_overdue_consents(self) -> List[ConsentRecord]:
        """获取所有逾期记录"""
        records = self.repository.list_all()
        overdue = []

        for record in records:
            if record.current_state == ConsentState.ARCHIVED:
                continue

            info = self.check_overdue(record.record_id)
            if info.get("is_overdue"):
                overdue.append(record)

        return overdue