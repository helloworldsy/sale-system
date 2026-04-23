import client from "./client";
import type { ApiResponse } from "./types";

export async function getHealth() {
  const res = await client.get<ApiResponse<{ database: string }>>("/system/health");
  return res.data;
}
