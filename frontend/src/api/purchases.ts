import client from "./client";
import type { ApiResponse, PurchaseRow, PurchaseDetail } from "./types";

export async function listPurchases(params?: { limit?: number; offset?: number }) {
  const res = await client.get<ApiResponse<PurchaseRow[]>>("/purchases", { params });
  return res.data;
}

export async function getPurchase(id: number) {
  const res = await client.get<ApiResponse<PurchaseDetail>>(`/purchases/${id}`);
  return res.data;
}

export async function createPurchase(body: {
  variant_id: number;
  source_site: string;
  quantity: number;
  unit_cost_foreign: number;
  foreign_currency?: string;
  exchange_rate: number;
  shipping_cost_cny?: number;
  tax_cost_cny?: number;
  other_cost_cny?: number;
  order_id_external?: string;
}) {
  const res = await client.post<ApiResponse<{ id: number }>>("/purchases", body);
  return res.data;
}
