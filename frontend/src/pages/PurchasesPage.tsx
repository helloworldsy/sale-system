import { useEffect, useState, useCallback } from "react";
import {
  Button,
  Card,
  Form,
  Input,
  InputNumber,
  Table,
  Tag,
  message,
} from "antd";
import type { ColumnsType } from "antd/es/table";
import PageContainer from "../components/PageContainer";
import { listPurchases, createPurchase } from "../api/purchases";
import type { PurchaseRow } from "../api/types";

const statusColor: Record<string, string> = {
  ordered: "blue",
  shipped: "orange",
  delivered: "green",
  cancelled: "red",
};

export default function PurchasesPage() {
  const [rows, setRows] = useState<PurchaseRow[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [page, setPage] = useState(1);
  const pageSize = 50;
  const [form] = Form.useForm();

  const load = useCallback(async (p = page) => {
    setLoading(true);
    try {
      const res = await listPurchases({
        limit: pageSize,
        offset: (p - 1) * pageSize,
      });
      setRows(res.data);
      setTotal(res.meta?.total ?? 0);
    } catch {
      message.error("Failed to load purchases");
    } finally {
      setLoading(false);
    }
  }, [page]);

  useEffect(() => { load(page); }, [page]);

  const onSubmit = async (values: Record<string, unknown>) => {
    setSubmitting(true);
    try {
      await createPurchase(values as Parameters<typeof createPurchase>[0]);
      message.success("Purchase order created");
      form.resetFields();
      load(1);
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { message?: string } } })?.response?.data?.message;
      message.error(msg || "Create failed");
    } finally {
      setSubmitting(false);
    }
  };

  const columns: ColumnsType<PurchaseRow> = [
    { title: "ID", dataIndex: "id", width: 60 },
    { title: "Variant", dataIndex: "variant_id", width: 80 },
    {
      title: "Status",
      dataIndex: "status",
      width: 100,
      render: (s: string) => (
        <Tag color={statusColor[s] || "default"}>{s}</Tag>
      ),
    },
    { title: "Qty", dataIndex: "quantity", width: 60, align: "right" },
    {
      title: "Unit Cost (CNY)",
      dataIndex: "total_unit_cost_cny",
      width: 130,
      align: "right",
      render: (v: string | null) => (v ? `¥ ${v}` : "—"),
    },
  ];

  return (
    <PageContainer title="Purchase Orders" subtitle="Record and track purchases">
      <Card title="New Purchase" bordered={false} style={{ marginBottom: 24 }}>
        <Form form={form} layout="vertical" onFinish={onSubmit} style={{ maxWidth: 600 }}>
          <Form.Item name="variant_id" label="Variant ID" rules={[{ required: true }]}>
            <InputNumber style={{ width: "100%" }} min={1} />
          </Form.Item>
          <Form.Item name="source_site" label="Source Site" rules={[{ required: true }]}>
            <Input placeholder="e.g. rei, backcountry" />
          </Form.Item>
          <Form.Item name="quantity" label="Quantity" initialValue={1} rules={[{ required: true }]}>
            <InputNumber style={{ width: "100%" }} min={1} />
          </Form.Item>
          <Form.Item name="unit_cost_foreign" label="Unit Cost (foreign)" rules={[{ required: true }]}>
            <InputNumber style={{ width: "100%" }} min={0} step={0.01} />
          </Form.Item>
          <Form.Item name="foreign_currency" label="Currency" initialValue="USD">
            <Input />
          </Form.Item>
          <Form.Item name="exchange_rate" label="Exchange Rate" rules={[{ required: true }]}>
            <InputNumber style={{ width: "100%" }} min={0} step={0.0001} />
          </Form.Item>
          <Form.Item name="shipping_cost_cny" label="Shipping (CNY)" initialValue={0}>
            <InputNumber style={{ width: "100%" }} min={0} step={0.01} />
          </Form.Item>
          <Form.Item name="tax_cost_cny" label="Tax (CNY)" initialValue={0}>
            <InputNumber style={{ width: "100%" }} min={0} step={0.01} />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" loading={submitting}>
              Create Purchase
            </Button>
          </Form.Item>
        </Form>
      </Card>

      <Card bordered={false}>
        <Table<PurchaseRow>
          rowKey="id"
          columns={columns}
          dataSource={rows}
          loading={loading}
          pagination={{
            current: page,
            pageSize,
            total,
            showSizeChanger: false,
            showTotal: (t) => `${t} orders`,
            onChange: (p) => setPage(p),
          }}
          size="middle"
        />
      </Card>
    </PageContainer>
  );
}
