from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from app.core.current_user import get_current_admin
from app.core.responses import ApiResponse
from app.schemas.admin_report import ReportGeneratePayload
from app.services.admin_report_service import (
    generate_report,
    get_download_logs,
    get_report_summary,
    get_report_types,
)

router = APIRouter()


# Fixed paths before any dynamic path

@router.get("/admin/reports/types", tags=["Admin Reports"])
async def admin_report_types(admin: dict[str, Any] = Depends(get_current_admin)):
    return ApiResponse.ok(get_report_types())


@router.get("/admin/reports/downloads", tags=["Admin Reports"])
async def admin_report_downloads(admin: dict[str, Any] = Depends(get_current_admin)):
    return ApiResponse.ok(get_download_logs())


@router.get("/admin/reports/summary", tags=["Admin Reports"])
async def admin_report_summary(admin: dict[str, Any] = Depends(get_current_admin)):
    return ApiResponse.ok(get_report_summary())


@router.post("/admin/reports/generate", tags=["Admin Reports"])
async def admin_generate_report(
    payload: ReportGeneratePayload,
    admin: dict[str, Any] = Depends(get_current_admin),
):
    return ApiResponse.ok(generate_report(admin, payload.model_dump()))
