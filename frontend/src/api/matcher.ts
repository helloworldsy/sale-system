import client from "./client";
import type { ApiResponse, MatchCandidateRow } from "./types";

export async function listCandidates() {
  const res = await client.get<ApiResponse<MatchCandidateRow[]>>("/matcher/candidates");
  return res.data;
}

export async function resolveCandidate(id: number, accept: boolean) {
  const res = await client.post<ApiResponse<{ resolved: boolean }>>(
    `/matcher/candidates/${id}/resolve`,
    { accept },
  );
  return res.data;
}

export async function alignVariant(variantId: number) {
  const res = await client.post<ApiResponse<{ logical_product_id: number }>>(
    `/matcher/variants/${variantId}/align`,
  );
  return res.data;
}

export async function mergeVariants(variant_ids: number[], target_logical_product_id: number) {
  const res = await client.post<ApiResponse<{ merged: boolean }>>("/matcher/merge", {
    variant_ids,
    target_logical_product_id,
  });
  return res.data;
}
