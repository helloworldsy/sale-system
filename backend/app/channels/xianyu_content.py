"""Generate Xianyu-oriented title, description, and image hints."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any, List, Optional

from app.config import get_settings


@dataclass
class PublishPackage:
    """Structured content for manual paste into Xianyu."""

    title: str
    description: str
    tags: List[str]
    list_price: Optional[Decimal]
    floor_price: Optional[Decimal]
    image_urls: List[str]


def _truncate_title(brand: str, model: str, max_len: int = 30) -> str:
    """Keep brand in first 5 chars where possible (§7.5.2)."""

    brand_short = brand[:5] if brand else ""
    remainder = max_len - len(brand_short) - 1
    core = model[: max(remainder, 0)]
    title = f"{brand_short} {core}".strip()
    return title[:max_len]


def build_xianyu_package(
    *,
    brand: str,
    canonical_name: str,
    size_hint: Optional[str],
    color_hint: Optional[str],
    primary_image_url: Optional[str],
    extra_image_urls: Optional[List[str]] = None,
    total_cost_cny: Optional[Decimal] = None,
    template: str = "professional",
) -> PublishPackage:
    """Build human-assisted publish payload."""

    settings = get_settings()
    margin = Decimal(str(settings.default_profit_margin))
    title = _truncate_title(brand, canonical_name.replace(brand, "").strip() or canonical_name)
    tags = ["户外", "徒步", brand] if brand else ["户外"]
    if template == "minimal":
        body_lines = [
            f"{canonical_name}",
            f"尺码: {size_hint or '见详情'} | 颜色: {color_hint or '见详情'}",
            "海外购入，订单截图见最后一图。",
        ]
    else:
        body_lines = [
            f"一句话卖点：{brand} {canonical_name}，户外实战好搭。",
            "",
            "[商品信息]",
            f"- 品牌: {brand}",
            f"- 品名: {canonical_name}",
            f"- 尺码: {size_hint or '见尺码表'}",
            f"- 颜色: {color_hint or '见图'}",
            "",
            "[购入渠道]",
            "海外官网购入，订单证明见最后一图（敏感信息已遮挡）。",
            "",
            "[成色说明]",
            "全新在库 / 如实描述。",
            "",
            "[交易说明]",
            "- 支持正规鉴定",
            "- 非真假问题不退换",
            "- 发货前可视频确认",
            "",
            "[关于价格]",
            "标价已接近底线，可小幅议价。",
        ]
    description = "\n".join(body_lines)
    list_price = None
    floor_price = None
    if total_cost_cny is not None:
        list_price = (total_cost_cny * (Decimal(1) + margin)).quantize(Decimal("0.01"))
        floor_price = (total_cost_cny * Decimal("1.05")).quantize(Decimal("0.01"))
    images: List[str] = []
    if primary_image_url:
        images.append(primary_image_url)
    if extra_image_urls:
        images.extend(extra_image_urls[:8])
    return PublishPackage(
        title=title,
        description=description,
        tags=tags,
        list_price=list_price,
        floor_price=floor_price,
        image_urls=images,
    )


def package_to_markdown(pkg: PublishPackage) -> str:
    """One-click copy friendly Markdown."""

    lines = [
        f"# {pkg.title}",
        "",
        pkg.description,
        "",
        f"标签建议: {' '.join('#' + t for t in pkg.tags)}",
    ]
    if pkg.list_price is not None:
        lines.append("")
        lines.append(f"建议标价: {pkg.list_price} CNY")
    if pkg.floor_price is not None:
        lines.append(f"议价底线: {pkg.floor_price} CNY")
    if pkg.image_urls:
        lines.append("")
        lines.append("图片 URL:")
        for url in pkg.image_urls:
            lines.append(f"- {url}")
    return "\n".join(lines)


def package_to_json_dict(pkg: PublishPackage) -> dict[str, Any]:
    """JSON export for tooling."""

    return {
        "title": pkg.title,
        "description": pkg.description,
        "tags": pkg.tags,
        "list_price": str(pkg.list_price) if pkg.list_price is not None else None,
        "floor_price": str(pkg.floor_price) if pkg.floor_price is not None else None,
        "image_urls": pkg.image_urls,
    }
