"""Alert rule configuration API."""

from typing import Any, List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.api.deps import DbSession, require_admin_token
from app.api.responses import ApiSuccess
from app.core.models.alert_rule import AlertRule
from app.exceptions import NotFoundError

router = APIRouter(dependencies=[Depends(require_admin_token)])


class AlertRuleCreate(BaseModel):
    """Create alert rule."""

    name: str = Field(max_length=200)
    rule_type: str = Field(max_length=50)
    scope_type: str = Field(default="specific_variant", max_length=50)
    scope_id: Optional[int] = None
    conditions: dict[str, Any] = Field(default_factory=dict)
    notification_channels: dict[str, Any] = Field(default_factory=dict)
    trigger_cooldown_minutes: int = Field(default=1440, ge=1, le=525600)
    is_critical: bool = False


@router.get("")
async def list_rules(session: DbSession) -> dict[str, Any]:
    """List alert rules."""

    rows = list((await session.execute(select(AlertRule))).scalars().all())
    data = [
        {
            "id": r.id,
            "name": r.name,
            "rule_type": r.rule_type,
            "scope_type": r.scope_type,
            "scope_id": r.scope_id,
            "is_active": r.is_active,
        }
        for r in rows
    ]
    return ApiSuccess(data=data).model_dump()


@router.post("")
async def create_rule(body: AlertRuleCreate, session: DbSession) -> dict[str, Any]:
    """Create a new alert rule."""

    rule = AlertRule(
        name=body.name,
        rule_type=body.rule_type,
        scope_type=body.scope_type,
        scope_id=body.scope_id,
        conditions=body.conditions,
        notification_channels=body.notification_channels,
        is_active=True,
        trigger_cooldown_minutes=body.trigger_cooldown_minutes,
        is_critical=body.is_critical,
    )
    session.add(rule)
    await session.commit()
    await session.refresh(rule)
    return ApiSuccess(data={"id": rule.id}).model_dump()


@router.patch("/{rule_id}/toggle")
async def toggle_rule(rule_id: int, session: DbSession) -> dict[str, Any]:
    """Flip is_active flag."""

    rule = await session.get(AlertRule, rule_id)
    if rule is None:
        raise NotFoundError(detail={"rule_id": rule_id})
    rule.is_active = not rule.is_active
    await session.commit()
    return ApiSuccess(data={"id": rule.id, "is_active": rule.is_active}).model_dump()
