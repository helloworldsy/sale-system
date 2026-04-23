import { useEffect, useState, useCallback } from "react";
import {
  Button,
  Card,
  Form,
  Input,
  InputNumber,
  Select,
  Switch,
  Table,
  Tag,
  Space,
  message,
} from "antd";
import { ReloadOutlined } from "@ant-design/icons";
import type { ColumnsType } from "antd/es/table";
import PageContainer from "../components/PageContainer";
import { listAlertRules, createAlertRule, toggleAlertRule } from "../api/alerts";
import type { AlertRuleRow } from "../api/types";

const RULE_TYPES = [
  { value: "price_below", label: "Price Below Threshold" },
  { value: "price_drop", label: "Price Drop (%)" },
  { value: "restock", label: "Restock" },
  { value: "lowest_history", label: "Lowest Historical Price" },
];

const SCOPE_TYPES = [
  { value: "all", label: "All Variants" },
  { value: "specific_variant", label: "Specific Variant" },
  { value: "category", label: "Category" },
];

export default function AlertRulesPage() {
  const [rows, setRows] = useState<AlertRuleRow[]>([]);
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [form] = Form.useForm();
  const [ruleType, setRuleType] = useState<string>("price_below");
  const [scopeType, setScopeType] = useState<string>("all");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await listAlertRules();
      setRows(res.data);
    } catch {
      message.error("Failed to load rules");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const onSubmit = async (values: Record<string, unknown>) => {
    setSubmitting(true);
    try {
      const conditions: Record<string, unknown> = {};
      if (ruleType === "price_below" && values.threshold != null) {
        conditions.threshold = values.threshold;
      }
      if (ruleType === "price_drop" && values.percent != null) {
        conditions.percent = values.percent;
      }
      await createAlertRule({
        name: values.name as string,
        rule_type: ruleType,
        scope_type: scopeType,
        scope_id: scopeType !== "all" ? (values.scope_id as number) : undefined,
        conditions,
        notification_channels: { telegram: true },
        trigger_cooldown_minutes: (values.cooldown_minutes as number) ?? 1440,
        is_critical: (values.is_critical as boolean) ?? false,
      });
      message.success("Rule created");
      form.resetFields();
      load();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { message?: string } } })?.response?.data?.message;
      message.error(msg || "Create failed");
    } finally {
      setSubmitting(false);
    }
  };

  const onToggle = async (id: number) => {
    try {
      await toggleAlertRule(id);
      load();
    } catch {
      message.error("Toggle failed");
    }
  };

  const columns: ColumnsType<AlertRuleRow> = [
    { title: "ID", dataIndex: "id", width: 60 },
    { title: "Name", dataIndex: "name", ellipsis: true },
    {
      title: "Type",
      dataIndex: "rule_type",
      width: 140,
      render: (t: string) => {
        const found = RULE_TYPES.find((r) => r.value === t);
        return found ? found.label : t;
      },
    },
    { title: "Scope", dataIndex: "scope_type", width: 120 },
    {
      title: "Active",
      dataIndex: "is_active",
      width: 80,
      render: (v: boolean, row) => (
        <Switch
          checked={v}
          size="small"
          onChange={() => onToggle(row.id)}
        />
      ),
    },
  ];

  return (
    <PageContainer
      title="Alert Rules"
      subtitle="Configure price monitoring and notification rules"
      extra={
        <Button icon={<ReloadOutlined />} onClick={load} loading={loading}>
          Refresh
        </Button>
      }
    >
      <Card title="New Alert Rule" bordered={false} style={{ marginBottom: 24 }}>
        <Form
          form={form}
          layout="vertical"
          onFinish={onSubmit}
          style={{ maxWidth: 600 }}
        >
          <Form.Item name="name" label="Rule Name" rules={[{ required: true }]}>
            <Input placeholder="e.g. Arc'teryx Alpha below $300" />
          </Form.Item>
          <Form.Item label="Rule Type">
            <Select
              value={ruleType}
              onChange={setRuleType}
              options={RULE_TYPES}
            />
          </Form.Item>
          {ruleType === "price_below" && (
            <Form.Item name="threshold" label="Threshold ($)" rules={[{ required: true }]}>
              <InputNumber style={{ width: "100%" }} min={0} step={0.01} />
            </Form.Item>
          )}
          {ruleType === "price_drop" && (
            <Form.Item name="percent" label="Drop Percentage (%)" rules={[{ required: true }]}>
              <InputNumber style={{ width: "100%" }} min={0} max={100} step={1} />
            </Form.Item>
          )}
          <Form.Item label="Scope">
            <Select
              value={scopeType}
              onChange={setScopeType}
              options={SCOPE_TYPES}
            />
          </Form.Item>
          {scopeType !== "all" && (
            <Form.Item name="scope_id" label="Scope ID" rules={[{ required: true }]}>
              <InputNumber style={{ width: "100%" }} min={1} />
            </Form.Item>
          )}
          <Form.Item name="cooldown_minutes" label="Cooldown (minutes)" initialValue={1440}>
            <InputNumber style={{ width: "100%" }} min={1} />
          </Form.Item>
          <Form.Item name="is_critical" label="Critical (bypass night suppression)" valuePropName="checked">
            <Switch />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" loading={submitting}>
              Create Rule
            </Button>
          </Form.Item>
        </Form>
      </Card>

      <Card bordered={false}>
        <Table<AlertRuleRow>
          rowKey="id"
          columns={columns}
          dataSource={rows}
          loading={loading}
          pagination={{ pageSize: 20, showTotal: (t) => `${t} rules` }}
          size="middle"
        />
      </Card>
    </PageContainer>
  );
}
