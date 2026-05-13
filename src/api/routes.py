"""API 路由定义"""
from typing import Optional, List
from datetime import datetime
from fastapi import APIRouter, HTTPException, Query, UploadFile, File, Header
from pydantic import BaseModel

from ..models import ConsentRecord, ConsentState, StateTransition
from ..service import ConsentService

router = APIRouter(prefix="/api/consents", tags=["consent"])

# 请求模型
class CreateConsentRequest(BaseModel):
    patient_name: str
    form_type: str
    operator: Optional[str] = None


class StateChangeResponse(BaseModel):
    record_id: str
    success: bool
    message: str
    record: Optional[dict] = None


# 全局服务实例
service = ConsentService()


def operator_from_header(x_operator_id: Optional[str] = Header(None)) -> Optional[str]:
    """从请求头获取操作人"""
    return x_operator_id


@router.get("/flow-status")
def get_flow_status():
    """获取流转状态统计"""
    return service.get_flow_status()


@router.get("/overdue")
def get_overdue_consents():
    """获取所有逾期同意书记录"""
    overdue_records = service.get_overdue_consents()
    return {
        "success": True,
        "data": [r.to_dict() for r in overdue_records],
        "count": len(overdue_records)
    }


@router.post("", response_model=dict)
def create_consent(request: CreateConsentRequest, x_operator_id: Optional[str] = Header(None)):
    """创建新同意书记录"""
    record = service.create_consent(
        patient_name=request.patient_name,
        form_type=request.form_type,
        operator=x_operator_id
    )
    return {
        "success": True,
        "message": "同意书创建成功",
        "data": record.to_dict()
    }


@router.get("", response_model=dict)
def list_consents(
    state: Optional[str] = Query(None),
    form_type: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None)
):
    """列出所有同意书（支持分页、状态过滤、表单类型过滤和患者姓名搜索）"""
    state_enum = None
    if state:
        try:
            state_enum = ConsentState(state)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"无效的状态值: {state}")

    records = service.list_consents(state=state_enum, form_type=form_type, page=page, page_size=page_size, search=search)

    return {
        "success": True,
        "data": [r.to_dict() for r in records],
        "pagination": {
            "page": page,
            "page_size": page_size
        }
    }


@router.get("/{record_id}", response_model=dict)
def get_consent(record_id: str):
    """获取单个同意书详情"""
    record = service.get_consent(record_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"同意书记录 {record_id} 不存在")
    return {
        "success": True,
        "data": record.to_dict()
    }


@router.post("/{record_id}/receive", response_model=StateChangeResponse)
def receive_consent(record_id: str, x_operator_id: Optional[str] = Header(None)):
    """护士确认收到"""
    record = service.receive_consent(record_id, operator=x_operator_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"同意书记录 {record_id} 不存在或状态转换非法")
    return StateChangeResponse(
        record_id=record_id,
        success=True,
        message="护士已确认收到",
        record=record.to_dict()
    )


@router.post("/{record_id}/sign", response_model=StateChangeResponse)
def sign_consent(record_id: str, x_operator_id: Optional[str] = Header(None)):
    """患者签字"""
    record = service.sign_consent(record_id, operator=x_operator_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"同意书记录 {record_id} 不存在或状态转换非法")
    return StateChangeResponse(
        record_id=record_id,
        success=True,
        message="患者已签字",
        record=record.to_dict()
    )


@router.post("/{record_id}/archive", response_model=StateChangeResponse)
def archive_consent(record_id: str, x_operator_id: Optional[str] = Header(None)):
    """归档"""
    record = service.archive_consent(record_id, operator=x_operator_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"同意书记录 {record_id} 不存在或状态转换非法")
    return StateChangeResponse(
        record_id=record_id,
        success=True,
        message="已归档",
        record=record.to_dict()
    )


@router.post("/{record_id}/upload")
async def upload_image(record_id: str, file: UploadFile = File(...)):
    """上传图片并做 OCR 识别"""
    # 读取图片内容
    contents = await file.read()

    # 调用服务处理
    result = service.upload_image(record_id, contents)

    if result is None:
        raise HTTPException(status_code=404, detail=f"同意书记录 {record_id} 不存在")

    return {
        "success": True,
        "message": "图片上传并识别成功",
        "data": {
            "extracted_fields": result.extracted_fields,
            "confidence": result.confidence,
            "raw_text": result.raw_text
        }
    }


@router.get("/{record_id}/history", response_model=dict)
def get_consent_history(record_id: str):
    """获取状态变更历史"""
    history = service.get_consent_history(record_id)
    if history is None:
        raise HTTPException(status_code=404, detail=f"同意书记录 {record_id} 不存在")
    return {
        "success": True,
        "data": [t.to_dict() for t in history]
    }


@router.get("/export")
def export_consents(format: str = Query("csv")):
    """导出同意书数据"""
    records = service.list_consents(page=1, page_size=10000)

    if format == "xlsx":
        import io
        from openpyxl import Workbook

        wb = Workbook()
        ws = wb.active
        ws.title = "同意书列表"

        # 表头
        headers = ["记录ID", "患者姓名", "表单类型", "当前状态", "创建时间", "更新时间", "操作人"]
        ws.append(headers)

        # 数据
        for record in records:
            ws.append([
                record.record_id,
                record.patient_name,
                record.form_type,
                record.current_state.value,
                record.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                record.updated_at.strftime("%Y-%m-%d %H:%M:%S"),
                record.operator or ""
            ])

        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)

        from fastapi.responses import StreamingResponse
        return StreamingResponse(
            buffer,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": "attachment; filename=consents.xlsx"}
        )
    else:
        # CSV 格式
        import csv
        import io

        output = io.StringIO()
        writer = csv.writer(output)

        # 表头
        writer.writerow(["记录ID", "患者姓名", "表单类型", "当前状态", "创建时间", "更新时间", "操作人"])

        # 数据
        for record in records:
            writer.writerow([
                record.record_id,
                record.patient_name,
                record.form_type,
                record.current_state.value,
                record.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                record.updated_at.strftime("%Y-%m-%d %H:%M:%S"),
                record.operator or ""
            ])

        output.seek(0)

        from fastapi.responses import StreamingResponse
        return StreamingResponse(
            io.BytesIO(output.read().encode("utf-8-sig")),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=consents.csv"}
        )