"""Rule evaluation after price updates."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Optional

import structlog
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.alerts.telegram_notifier import send_telegram_message
from app.core.models.alert_rule import AlertRule
from app.core.models.logical_product import LogicalProduct
from app.core.models.price_history import PriceHistory
from app.core.models.product_variant import ProductVariant

logger = structlog.get_logger(__name__)


def _local_hour(settings_tz: str) -> int:
    """Approximate local hour using UTC (MVP: use configured TZ name via zoneinfo)."""

    try:
        from zoneinfo import ZoneInfo

        tz = ZoneInfo(settings_tz)
        return datetime.now(tz).hour
    except Exception:
        return datetime.now(timezone.utc).hour


def _is_night_suppression_hour(local_hour: int) -> bool:
    """23:00-08:00 local: suppress non-critical alerts."""

    return local_hour >= 23 or local_hour < 8


async def evaluate_alerts_for_variant(session: AsyncSession, variant_id: int) -> None:
    """Evaluate active rules affecting this variant."""

    from app.config import get_settings

    settings = get_settings()
    local_h = _local_hour(settings.timezone)

    stmt = (
        select(ProductVariant)
        .options(
            selectinload(ProductVariant.logical_product),
        )
        .where(ProductVariant.id == variant_id)
    )
    variant = (await session.execute(stmt)).scalar_one_or_none()
    if variant is None:
        return

    rules_result = await session.execute(select(AlertRule).where(AlertRule.is_active.is_(True)))
    rules = list(rules_result.scalars().all())

    latest_stmt = (
        select(PriceHistory)
        .where(PriceHistory.variant_id == variant_id)
        .order_by(PriceHistory.time.desc())
        .limit(1)
    )
    latest = (await session.execute(latest_stmt)).scalar_one_or_none()
    if latest is None:
        return

    prev_stmt = (
        select(PriceHistory)
        .where(PriceHistory.variant_id == variant_id)
        .order_by(PriceHistory.time.desc())
        .offset(1)
        .limit(1)
    )
    previous = (await session.execute(prev_stmt)).scalar_one_or_none()

    logical: LogicalProduct = variant.logical_product
    for rule in rules:
        if not _rule_applies(rule, variant, logical):
            continue
        if not await _conditions_met(session, rule, latest, previous, variant):
            continue
        if not _cooldown_allows(rule):
            continue
        if _is_night_suppression_hour(local_h) and not rule.is_critical:
            logger.info("alert_suppressed_night", rule_id=rule.id)
            continue
        await _fire_rule(session, rule, variant, logical, latest)
        rule.last_triggered_at = datetime.now(timezone.utc)


def _rule_applies(rule: AlertRule, variant: ProductVariant, logical: LogicalProduct) -> bool:
    if rule.scope_type == "all":
        return True
    if rule.scope_type == "specific_variant" and rule.scope_id == variant.id:
        return True
    if rule.scope_type == "category" and logical.category_id == rule.scope_id:
        return True
    return False


async def _conditions_met(
    session: AsyncSession,
    rule: AlertRule,
    latest: PriceHistory,
    previous: Optional[PriceHistory],
    variant: ProductVariant,
) -> bool:
    conditions: dict[str, Any] = rule.conditions or {}
    rule_type = rule.rule_type
    if rule_type == "price_below":
        threshold = Decimal(str(conditions.get("threshold", "0")))
        return latest.price <= threshold
    if rule_type == "price_drop":
        pct = Decimal(str(conditions.get("percent", "0")))
        if previous is None:
            return False
        if previous.price <= 0:
            return False
        drop = (previous.price - latest.price) / previous.price * Decimal(100)
        return drop >= pct
    if rule_type == "restock":
        if previous is None:
            return False
        was_out = not previous.availability or previous.stock_status == "out_of_stock"
        now_in = latest.availability and latest.stock_status != "out_of_stock"
        return was_out and now_in
    if rule_type == "lowest_history":
        min_stmt = select(func.min(PriceHistory.price)).where(
            PriceHistory.variant_id == variant.id,
            PriceHistory.time < latest.time,
        )
        result = await session.execute(min_stmt)
        historical_min = result.scalar()
        if historical_min is None:
            return False
        return latest.price <= historical_min
    return False


def _cooldown_allows(rule: AlertRule) -> bool:
    if rule.last_triggered_at is None:
        return True
    delta = timedelta(minutes=rule.trigger_cooldown_minutes)
    return datetime.now(timezone.utc) - rule.last_triggered_at > delta


async def _fire_rule(
    _session: AsyncSession,
    rule: AlertRule,
    variant: ProductVariant,
    logical: LogicalProduct,
    latest: PriceHistory,
) -> None:
    text = (
        f"🚨 {rule.name}\n"
        f"📦 {logical.canonical_name}\n"
        f"💰 {latest.price} {latest.currency} @ {latest.site_id}\n"
        f"🔗 {variant.site_mappings.get(latest.site_id, {}).get('url', '')}"
    )
    channels = rule.notification_channels or {}
    if channels.get("telegram", True):
        await send_telegram_message(text, photo_url=logical.primary_image_url)
    logger.info("alert_fired", rule_id=rule.id, variant_id=variant.id)
