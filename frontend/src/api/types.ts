/** Shared API response types. */

export interface ResponseMeta {
  page: number;
  page_size: number;
  total: number;
}

export interface ApiResponse<T> {
  code: number;
  message: string;
  data: T;
  meta?: ResponseMeta;
}

export interface VariantRow {
  id: number;
  logical_product_id: number;
  variant_key: string;
  current_best_price: string | null;
  current_best_site: string | null;
  availability_status: string | null;
  next_check_at: string | null;
  canonical_name: string;
}

export interface VariantDetail extends VariantRow {
  site_mappings: Record<string, { sku?: string; url?: string }>;
  urls: Array<{ site_id: string; url: string }>;
}

export interface ProductRow {
  id: number;
  core_id: string;
  canonical_name: string;
  brand: string;
  lifecycle_status: string;
  monitoring_status: string;
  variant_count: number;
}

export interface PurchaseRow {
  id: number;
  variant_id: number;
  status: string;
  quantity: number;
  total_unit_cost_cny: string | null;
}

export interface PurchaseDetail extends PurchaseRow {
  unit_cost_foreign: string | null;
  foreign_currency: string;
  exchange_rate: string | null;
  order_date: string | null;
}

export interface InventoryRow {
  id: number;
  variant_id: number;
  purchase_order_id: number;
  status: string;
  quantity_available: number;
  quantity_locked: number;
  quantity_sold: number;
}

export interface ChannelListingRow {
  id: number;
  variant_id: number;
  channel_type: string;
  listing_status: string;
  external_item_id: string | null;
}

export interface MatchCandidateRow {
  id: number;
  source_variant_id: number;
  target_logical_product_id: number;
  confidence_score: number;
  match_tier: string;
  status: string;
}

export interface RateRow {
  id: number;
  rate_date: string;
  base_currency: string;
  quote_currency: string;
  rate: string;
  source: string;
}

export interface AlertRuleRow {
  id: number;
  name: string;
  rule_type: string;
  scope_type: string;
  scope_id: number | null;
  is_active: boolean;
}

export interface SiteRow {
  id: string;
  name: string;
  domain: string;
  is_active: boolean;
  health_score: number;
  adapter_class: string;
}
