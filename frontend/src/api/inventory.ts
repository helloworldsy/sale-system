import client from "./client";
import type { ApiResponse, InventoryRow } from "./types";

export async function listInventory(params?: { limit?: number; offset?: number }) {
  const res = await client.get<ApiResponse<InventoryRow[]>>("/inventory", { params });
  return res.data;
}

export async function markArrived(
  id: number,
  body?: { actual_shipping_cny?: number; actual_tax_cny?: number },
) {
  const res = await client.post<ApiResponse<{ id: number; status: string }>>(
    `/inventory/${id}/arrive`,
    body ?? {},
  );
  return res.data;
}

export async function lockStock(id: number, quantity: number) {
  const res = await client.post<ApiResponse<{ locked: boolean }>>(
    `/inventory/${id}/lock`,
    { quantity },
  );
  return res.data;
}

export async function releaseStock(id: number, quantity: number) {
  const res = await client.post<ApiResponse<{ released: boolean }>>(
    `/inventory/${id}/release`,
    { quantity },
  );
  return res.data;
}

export async function sellStock(id: number, quantity: number) {
  const res = await client.post<ApiResponse<{ sold: boolean }>>(
    `/inventory/${id}/sell`,
    { quantity },
  );
  return res.data;
}
