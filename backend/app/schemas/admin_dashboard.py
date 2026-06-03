from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class DashboardCard(BaseModel):
    key: str
    title: str
    value: int | float | str
    subtitle: str | None = None
    trend: str | None = None
    status: str | None = None


class DashboardAlert(BaseModel):
    id: str
    severity: str
    title: str
    description: str
    module: str
    action_route: str | None = None


class AdminDashboardResponse(BaseModel):
    summary_cards: list[DashboardCard]
    attendance_summary: dict[str, Any]
    target_summary: dict[str, Any]
    store_performance: list[dict[str, Any]]
    department_performance: list[dict[str, Any]]
    manager_summary: list[dict[str, Any]]
    employee_summary: dict[str, Any]
    lms_summary: dict[str, Any]
    incentive_summary: dict[str, Any]
    certificate_summary: dict[str, Any]
    alerts: list[DashboardAlert]
    charts: dict[str, Any]
    recent_activity: list[dict[str, Any]]
