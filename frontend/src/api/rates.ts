import client from "./client";
import type { ApiResponse, RateRow } from "./types";

export async function listRates(params?: { limit?: number; offset?: number }) {
  const res = await client.get<ApiResponse<RateRow[]>>("/rates", { params });
  return res.data;
}

export async function upsertRate(body: {
  rate_date: string;
  base_currency: string;
  quote_currency?: string;
  rate: number;
  source?: string;
}) {
  const res = await client.post<ApiResponse<{ saved: boolean }>>("/rates", body);
  return res.data;
}
