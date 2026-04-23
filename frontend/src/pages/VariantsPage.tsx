import { useEffect, useState, useCallback } from "react";
import {
  Button,
  Card,
  Checkbox,
  Form,
  Input,
  Table,
  Tag,
  message,
  Space,
} from "antd";
import { ReloadOutlined, PlusOutlined } from "@ant-design/icons";
import type { ColumnsType } from "antd/es/table";
import PageContainer from "../components/PageContainer";
import { listVariants, ingestUrl, collectVariant } from "../api/variants";
import type { VariantRow } from "../api/types";

const statusColor: Record<string, string> = {
  in_stock: "green",
  low_stock: "orange",
  out_of_stock: "red",
};

export default function VariantsPage() {
  const [rows, setRows] = useState<VariantRow[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [page, setPage] = useState(1);
  const pageSize = 50;
  const [form] = Form.useForm();
  const [ingesting, setIngesting] = useState(false);
  const [collectingId, setCollectingId] = useState<number | null>(null);

  const load = useCallback(async (p = page) => {
    setLoading(true);
    try {
      const res = await listVariants({
        limit: pageSize,
        offset: (p - 1) * pageSize,
      });
      setRows(res.data);
      setTotal(res.meta?.total ?? 0);
    } catch {
      message.error("Failed to load variants");
    } finally {
      setLoading(false);
    }
  }, [page]);

  useEffect(() => { load(page); }, [page]);

  const onIngest = async (values: { url: string; site_id?: string; skip_reachability_check?: boolean }) => {
    setIngesting(true);
    try {
      const res = await ingestUrl({
        url: values.url,
        site_id: values.site_id || undefined,
        skip_reachability_check: values.skip_reachability_check ?? false,
      });
      message.success(`Ingested: ${res.data.variant_ids.length} variant(s)`);
      form.resetFields();
      load(1);
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { message?: string } } })?.response?.data?.message;
      message.error(msg || "Ingest failed");
    } finally {
      setIngesting(false);
    }
  };

  const onCollect = async (id: number) => {
    setCollectingId(id);
    try {
      await collectVariant(id);
      message.success("Collection dispatched");
      setTimeout(() => load(page), 3000);
    } catch {
      message.error("Collect failed");
    } finally {
      setCollectingId(null);
    }
  };

  const columns: ColumnsType<VariantRow> = [
    { title: "ID", dataIndex: "id", width: 60 },
    { title: "Product", dataIndex: "canonical_name", ellipsis: true },
    { title: "Key", dataIndex: "variant_key", width: 100 },
    {
      title: "Best Price",
      dataIndex: "current_best_price",
      width: 110,
      render: (v: string | null) =>
        v ? <span style={{ fontWeight: 600 }}>$ {v}</span> : "—",
    },
    { title: "Site", dataIndex: "current_best_site", width: 100 },
    {
      title: "Status",
      dataIndex: "availability_status",
      width: 110,
      render: (s: string | null) =>
        s ? <Tag color={statusColor[s] || "default"}>{s}</Tag> : "—",
    },
    {
      title: "Next Check",
      dataIndex: "next_check_at",
      width: 170,
      render: (v: string | null) =>
        v ? new Date(v).toLocaleString() : "—",
    },
    {
      title: "Actions",
      width: 120,
      render: (_, row) => (
        <Button
          size="small"
          loading={collectingId === row.id}
          onClick={() => onCollect(row.id)}
        >
          Collect
        </Button>
      ),
    },
  ];

  return (
    <PageContainer
      title="Variants"
      subtitle="Monitor product URLs and track prices"
      extra={
        <Button
          icon={<ReloadOutlined />}
          onClick={() => load(page)}
          loading={loading}
        >
          Refresh
        </Button>
      }
    >
      <Card
        title="Add Product URL"
        bordered={false}
        style={{ marginBottom: 24 }}
      >
        <Form form={form} layout="inline" onFinish={onIngest}>
          <Form.Item
            name="url"
            rules={[{ required: true, message: "URL required" }]}
            style={{ flex: 1 }}
          >
            <Input placeholder="https://www.rei.com/product/..." />
          </Form.Item>
          <Form.Item name="site_id">
            <Input placeholder="site_id (auto)" style={{ width: 120 }} />
          </Form.Item>
          <Form.Item name="skip_reachability_check" valuePropName="checked">
            <Checkbox>Skip check</Checkbox>
          </Form.Item>
          <Form.Item>
            <Button
              type="primary"
              htmlType="submit"
              icon={<PlusOutlined />}
              loading={ingesting}
            >
              Ingest
            </Button>
          </Form.Item>
        </Form>
      </Card>

      <Card bordered={false}>
        <Table<VariantRow>
          rowKey="id"
          columns={columns}
          dataSource={rows}
          loading={loading}
          pagination={{
            current: page,
            pageSize,
            total,
            showSizeChanger: false,
            showTotal: (t) => `${t} variants`,
            onChange: (p) => setPage(p),
          }}
          size="middle"
          scroll={{ x: 900 }}
        />
      </Card>
    </PageContainer>
  );
}
