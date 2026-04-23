"""Aggregate API v1 routes."""

from fastapi import APIRouter

from app.api.v1 import (
    alert_rules,
    channels,
    inventory,
    matcher,
    prices,
    products,
    purchases,
    rates,
    sites,
    system,
    variants,
)

api_router = APIRouter()
api_router.include_router(system.router, prefix="/system", tags=["system"])
api_router.include_router(sites.router, prefix="/sites", tags=["sites"])
api_router.include_router(products.router, prefix="/products", tags=["products"])
api_router.include_router(variants.router, prefix="/variants", tags=["variants"])
api_router.include_router(prices.router, prefix="/prices", tags=["prices"])
api_router.include_router(alert_rules.router, prefix="/alert-rules", tags=["alert-rules"])
api_router.include_router(purchases.router, prefix="/purchases", tags=["purchases"])
api_router.include_router(inventory.router, prefix="/inventory", tags=["inventory"])
api_router.include_router(channels.router, prefix="/channels", tags=["channels"])
api_router.include_router(matcher.router, prefix="/matcher", tags=["matcher"])
api_router.include_router(rates.router, prefix="/rates", tags=["rates"])
