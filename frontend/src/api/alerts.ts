import client from "./client";
import type { ApiResponse, AlertRuleRow } from "./types";

export async function listAlertRules() {
  const res = await client.get<ApiResponse<AlertRuleRow[]>>("/alert-rules");
  return res.data;
}

export async function createAlertRule(body: {
  name: string;
  rule_type: string;
  scope_type?: string;
  scope_id?: number;
  conditions: Record<string, unknown>;
  notification_channels?: Record<string, unknown>;
  trigger_cooldown_minutes?: number;
  is_critical?: boolean;
}) {
  const res = await client.post<ApiResponse<{ id: number }>>("/alert-rules", body);
  return res.data;
}

export async function toggleAlertRule(id: number) {
  const res = await client.patch<ApiResponse<{ id: number; is_active: boolean }>>(
    `/alert-rules/${id}/toggle`,
  );
  return res.data;
}
