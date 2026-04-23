import client from "./client";
import type { ApiResponse, ChannelListingRow } from "./types";

export async function generateXianyuPackage(body: {
  variant_id: number;
  template?: string;
  total_cost_cny?: number;
}) {
  const res = await client.post<
    ApiResponse<{ markdown: string; json: Record<string, unknown> }>
  >("/channels/xianyu/package", body);
  return res.data;
}

export async function listListings(params?: { limit?: number; offset?: number }) {
  const res = await client.get<ApiResponse<ChannelListingRow[]>>("/channels/listings", {
    params,
  });
  return res.data;
}

export async function createListing(body: {
  variant_id: number;
  inventory_id?: number;
  channel_type?: string;
  publish_data?: Record<string, unknown>;
  listed_price?: number;
  floor_price?: number;
}) {
  const res = await client.post<ApiResponse<{ id: number }>>("/channels/listings", body);
  return res.data;
}

export async function patchExternalId(id: number, external_item_id: string) {
  const res = await client.patch<ApiResponse<{ id: number }>>(
    `/channels/listings/${id}/external`,
    { external_item_id },
  );
  return res.data;
}
