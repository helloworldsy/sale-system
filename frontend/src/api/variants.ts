import client from "./client";
import type { ApiResponse, VariantRow, VariantDetail } from "./types";

export async function listVariants(params?: {
  active_only?: boolean;
  limit?: number;
  offset?: number;
}) {
  const res = await client.get<ApiResponse<VariantRow[]>>("/variants", { params });
  return res.data;
}

export async function getVariant(id: number) {
  const res = await client.get<ApiResponse<VariantDetail>>(`/variants/${id}`);
  return res.data;
}

export async function ingestUrl(body: {
  url: string;
  site_id?: string;
  skip_reachability_check?: boolean;
}) {
  const res = await client.post<
    ApiResponse<{ logical_product_id: number; variant_ids: number[]; site_id: string }>
  >("/variants/ingest-url", body);
  return res.data;
}

export async function collectVariant(id: number) {
  const res = await client.post<
    ApiResponse<{ task_id: string; variant_id: number; status: string }>
  >(`/variants/${id}/collect`);
  return res.data;
}
