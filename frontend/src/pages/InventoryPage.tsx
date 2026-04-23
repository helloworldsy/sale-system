import { useEffect, useState, useCallback } from "react";
import {
  Button,
  Card,
  Form,
  InputNumber,
  Table,
  Tag,
  Space,
  message,
} from "antd";
import type { ColumnsType } from "antd/es/table";
import PageContainer from "../components/PageContainer";
import { listInventory, markArrived } from "../api/inventory";
import type { InventoryRow } from "../api/types";

const statusColor: Record<string, string> = {
  in_transit: "orange",
  in_stock: "green",
  depleted: "default",
};

export default function InventoryPage() {
  const [rows, setRows] = useState<InventoryRow[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [page, setPage] = useState(1);
  const pageSize = 50;
  const [form] = Form.useForm();
  const [submitting, setSubmitting] = useState(false);

  const load = useCallback(async (p = page) => {
    setLoading(true);
    try {
      const res = await listInventory({
        limit: pageSize,
        offset: (p - 1) * pageSize,
      });
      setRows(res.data);
      setTotal(res.meta?.total ?? 0);
    } catch {
      message.error("Failed to load inventory");
    } finally {
      setLoading(false);
    }
  }, [page]);

  useEffect(() => { load(page); }, [page]);

  const onArrive = async (values: {
    inventory_id: number;
    actual_shipping_cny?: number;
    actual_tax_cny?: number;
  }) => {
    setSubmitting(true);
    try {
      await markArrived(values.inventory_id, {
        actual_shipping_cny: values.actual_shipping_cny,
        actual_tax_cny: values.actual_tax_cny,
      });
      message.success("Inventory marked as arrived");
      form.resetFields();
      load(page);
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { message?: string } } })?.response?.data?.message;
      message.error(msg || "Failed");
    } finally {
      setSubmitting(false);
    }
  };

  const columns: ColumnsType<InventoryRow> = [
    { title: "ID", dataIndex: "id", width: 60 },
    { title: "Variant", dataIndex: "variant_id", width: 80 },
    { title: "PO", dataIndex: "purchase_order_id", width: 60 },
    {
      title: "Status",
      dataIndex: "status",
      width: 100,
      render: (s: string) => (
        <Tag color={statusColor[s] || "default"}>{s}</Tag>
      ),
    },
    {
      title: "Available",
      dataIndex: "quantity_available",
      width: 90,
      align: "right",
    },
    {
      title: "Locked",
      dataIndex: "quantity_locked",
      width: 80,
      align: "right",
    },
    {
      title: "Sold",
      dataIndex: "quantity_sold",
      width: 70,
      align: "right",
    },
  ];

  return (
    <PageContainer title="Inventory" subtitle="Track stock from transit to sale">
      <Card title="Receive Shipment" bordered={false} style={{ marginBottom: 24 }}>
        <Form form={form} layout="inline" onFinish={onArrive}>
          <Form.Item name="inventory_id" rules={[{ required: true }]}>
            <InputNumber placeholder="Inventory ID" min={1} />
          </Form.Item>
          <Form.Item name="actual_shipping_cny">
            <InputNumber placeholder="Actual shipping (CNY)" min={0} step={0.01} />
          </Form.Item>
          <Form.Item name="actual_tax_cny">
            <InputNumber placeholder="Actual tax (CNY)" min={0} step={0.01} />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" loading={submitting}>
              Mark Arrived
            </Button>
          </Form.Item>
        </Form>
      </Card>

      <Card bordered={false}>
        <Table<InventoryRow>
          rowKey="id"
          columns={columns}
          dataSource={rows}
          loading={loading}
          pagination={{
            current: page,
            pageSize,
            total,
            showSizeChanger: false,
            showTotal: (t) => `${t} rows`,
            onChange: (p) => setPage(p),
          }}
          size="middle"
        />
      </Card>
    </PageContainer>
  );
}
