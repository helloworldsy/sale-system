"""Initial schema for outdoor reseller system."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260320_0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")

    op.create_table(
        "sites",
        sa.Column("id", sa.String(length=20), nullable=False),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("domain", sa.String(length=100), nullable=False),
        sa.Column("base_url", sa.String(length=200), nullable=True),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("timezone", sa.String(length=50), nullable=False),
        sa.Column("adapter_class", sa.String(length=100), nullable=False),
        sa.Column("request_config", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("anti_detection_config", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("rate_limits", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("health_score", sa.Integer(), nullable=False),
        sa.Column("last_success_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "categories",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("parent_id", sa.Integer(), nullable=True),
        sa.Column("attributes_def", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["parent_id"], ["categories.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "logical_products",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("core_id", sa.String(length=64), nullable=False),
        sa.Column("canonical_name", sa.String(length=255), nullable=False),
        sa.Column("brand", sa.String(length=50), nullable=False),
        sa.Column("family", sa.String(length=100), nullable=True),
        sa.Column("generation", sa.String(length=20), nullable=True),
        sa.Column("variant_type", sa.String(length=50), nullable=True),
        sa.Column("category_id", sa.Integer(), nullable=True),
        sa.Column("attributes_schema", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("primary_image_url", sa.String(length=500), nullable=True),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("monitoring_status", sa.String(length=20), nullable=False),
        sa.Column("lifecycle_status", sa.String(length=40), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["category_id"], ["categories.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("core_id"),
    )
    op.create_index("ix_logical_products_brand", "logical_products", ["brand"])
    op.create_index("ix_logical_products_core_id", "logical_products", ["core_id"])
    op.execute(
        "CREATE INDEX ix_logical_products_name_trgm ON logical_products "
        "USING gin (canonical_name gin_trgm_ops)"
    )

    op.create_table(
        "product_variants",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("logical_product_id", sa.Integer(), nullable=False),
        sa.Column("variant_key", sa.String(length=100), nullable=False),
        sa.Column("normalized_attributes", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("size_normalized", sa.String(length=20), nullable=True),
        sa.Column("color_normalized", sa.String(length=50), nullable=True),
        sa.Column("site_mappings", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("current_best_price", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("current_best_site", sa.String(length=20), nullable=True),
        sa.Column("availability_status", sa.String(length=20), nullable=False),
        sa.Column("priority_score", sa.Integer(), nullable=False),
        sa.Column("check_interval_minutes", sa.Integer(), nullable=False),
        sa.Column("last_check_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("next_check_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_price_change_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("upc_ean", sa.String(length=32), nullable=True),
        sa.Column("manufacturer_sku", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["logical_product_id"], ["logical_products.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_product_variants_next_check_at", "product_variants", ["next_check_at"])
    op.create_index("ix_product_variants_upc_ean", "product_variants", ["upc_ean"])
    op.create_index("ix_product_variants_manufacturer_sku", "product_variants", ["manufacturer_sku"])
    op.create_index(
        "idx_variants_next_check",
        "product_variants",
        ["next_check_at"],
        postgresql_where=sa.text("is_active = true"),
    )
    op.create_index("idx_variants_logical_product", "product_variants", ["logical_product_id"])
    op.create_index(
        "idx_variants_best_price",
        "product_variants",
        ["current_best_price", "availability_status"],
    )

    op.create_table(
        "variant_urls",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("variant_id", sa.Integer(), nullable=False),
        sa.Column("site_id", sa.String(length=20), nullable=False),
        sa.Column("url", sa.String(length=2000), nullable=False),
        sa.Column("site_sku", sa.String(length=128), nullable=True),
        sa.Column("last_checked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_status", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["site_id"], ["sites.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["variant_id"], ["product_variants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("site_id", "url", name="uq_variant_urls_site_url"),
    )
    op.create_index("ix_variant_urls_variant_id", "variant_urls", ["variant_id"])
    op.create_index("ix_variant_urls_site_id", "variant_urls", ["site_id"])

    op.create_table(
        "price_history",
        sa.Column("time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("variant_id", sa.Integer(), nullable=False),
        sa.Column("site_id", sa.String(length=20), nullable=False),
        sa.Column("price", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("original_price", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("availability", sa.Boolean(), nullable=False),
        sa.Column("stock_status", sa.String(length=20), nullable=True),
        sa.Column("discount_info", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("raw_response", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(["variant_id"], ["product_variants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("time", "variant_id", "site_id", name="pk_price_history"),
    )
    op.execute(
        "CREATE INDEX idx_price_history_variant_time ON price_history (variant_id, time DESC)"
    )
    op.execute(
        "CREATE INDEX idx_price_history_site_time ON price_history (site_id, time DESC)"
    )

    op.create_table(
        "alert_rules",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("rule_type", sa.String(length=50), nullable=False),
        sa.Column("scope_type", sa.String(length=20), nullable=False),
        sa.Column("scope_id", sa.Integer(), nullable=True),
        sa.Column("conditions", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("notification_channels", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("last_triggered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("trigger_cooldown_minutes", sa.Integer(), nullable=False),
        sa.Column("is_critical", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_alert_rules_rule_type", "alert_rules", ["rule_type"])

    op.create_table(
        "entity_match_candidates",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("source_variant_id", sa.Integer(), nullable=False),
        sa.Column("target_logical_product_id", sa.Integer(), nullable=True),
        sa.Column("target_variant_id", sa.Integer(), nullable=True),
        sa.Column("confidence_score", sa.Float(), nullable=False),
        sa.Column("match_tier", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("detail", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["source_variant_id"], ["product_variants.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["target_logical_product_id"], ["logical_products.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["target_variant_id"], ["product_variants.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_entity_match_source", "entity_match_candidates", ["source_variant_id"])
    op.create_index("ix_entity_match_target_lp", "entity_match_candidates", ["target_logical_product_id"])

    op.create_table(
        "purchase_orders",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("variant_id", sa.Integer(), nullable=False),
        sa.Column("source_site", sa.String(length=20), nullable=False),
        sa.Column("order_date", sa.Date(), nullable=True),
        sa.Column("order_id_external", sa.String(length=100), nullable=True),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_cost_foreign", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("foreign_currency", sa.String(length=3), nullable=False),
        sa.Column("exchange_rate", sa.Numeric(precision=10, scale=6), nullable=True),
        sa.Column("unit_cost_cny", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("shipping_cost_cny", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("tax_cost_cny", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("other_cost_cny", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("total_unit_cost_cny", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("cost_breakdown", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("tracking_number", sa.String(length=100), nullable=True),
        sa.Column("estimated_arrival", sa.Date(), nullable=True),
        sa.Column("actual_arrival", sa.Date(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("cost_locked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["variant_id"], ["product_variants.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_purchase_orders_variant_id", "purchase_orders", ["variant_id"])

    op.create_table(
        "inventory",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("variant_id", sa.Integer(), nullable=False),
        sa.Column("purchase_order_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("quantity_initial", sa.Integer(), nullable=False),
        sa.Column("quantity_available", sa.Integer(), nullable=False),
        sa.Column("quantity_locked", sa.Integer(), nullable=False),
        sa.Column("quantity_sold", sa.Integer(), nullable=False),
        sa.Column("storage_location", sa.String(length=50), nullable=True),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["purchase_order_id"], ["purchase_orders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["variant_id"], ["product_variants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_inventory_variant_id", "inventory", ["variant_id"])
    op.create_index("ix_inventory_purchase_order_id", "inventory", ["purchase_order_id"])
    op.create_index(
        "idx_inventory_status",
        "inventory",
        ["status", "quantity_available"],
    )

    op.create_table(
        "channel_listings",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("variant_id", sa.Integer(), nullable=False),
        sa.Column("inventory_id", sa.Integer(), nullable=True),
        sa.Column("channel_type", sa.String(length=20), nullable=False),
        sa.Column("channel_account", sa.String(length=50), nullable=False),
        sa.Column("external_item_id", sa.String(length=100), nullable=True),
        sa.Column("listing_status", sa.String(length=20), nullable=False),
        sa.Column("publish_data", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("listed_price", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("floor_price", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("stats_snapshot", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["inventory_id"], ["inventory.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["variant_id"], ["product_variants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_channel_listings_variant_id", "channel_listings", ["variant_id"])
    op.create_index("ix_channel_listings_channel_type", "channel_listings", ["channel_type"])
    op.create_index(
        "idx_listings_status",
        "channel_listings",
        ["listing_status", "channel_type"],
    )

    op.create_table(
        "exchange_rates",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("rate_date", sa.Date(), nullable=False),
        sa.Column("base_currency", sa.String(length=3), nullable=False),
        sa.Column("quote_currency", sa.String(length=3), nullable=False),
        sa.Column("rate", sa.Numeric(precision=12, scale=6), nullable=False),
        sa.Column("source", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("rate_date", "base_currency", name="uq_exchange_rates_date_base"),
    )
    op.create_index("ix_exchange_rates_rate_date", "exchange_rates", ["rate_date"])

    op.execute(
        """
        INSERT INTO sites (id, name, domain, currency, timezone, adapter_class,
            request_config, anti_detection_config, rate_limits, is_active, health_score)
        VALUES
        ('rei', 'REI', 'rei.com', 'USD', 'America/Los_Angeles', 'ReiAdapter',
            '{}'::jsonb, '{}'::jsonb, '{}'::jsonb, true, 100),
        ('backcountry', 'Backcountry', 'backcountry.com', 'USD', 'America/Denver', 'BackcountryAdapter',
            '{}'::jsonb, '{}'::jsonb, '{}'::jsonb, true, 100),
        ('generic', 'Generic HTML', 'example.com', 'USD', 'UTC', 'GenericAdapter',
            '{}'::jsonb, '{}'::jsonb, '{}'::jsonb, true, 100)
        ON CONFLICT (id) DO NOTHING
        """
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS idx_price_history_site_time")
    op.execute("DROP INDEX IF EXISTS idx_price_history_variant_time")
    op.drop_table("exchange_rates")
    op.drop_table("channel_listings")
    op.drop_table("inventory")
    op.drop_table("purchase_orders")
    op.drop_table("entity_match_candidates")
    op.drop_table("alert_rules")
    op.drop_table("price_history")
    op.drop_table("variant_urls")
    op.drop_table("product_variants")
    op.execute("DROP INDEX IF EXISTS ix_logical_products_name_trgm")
    op.drop_table("logical_products")
    op.drop_table("categories")
    op.drop_table("sites")
