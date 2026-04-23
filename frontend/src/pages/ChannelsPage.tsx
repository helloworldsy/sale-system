import { useEffect, useState, useCallback } from "react";
import {
  Button,
  Card,
  Form,
  Input,
  InputNumber,
  Table,
  Tabs,
  Tag,
  message,
  Typography,
} from "antd";
import { CopyOutlined } from "@ant-design/icons";
import type { ColumnsType } from "antd/es/table";
import PageContainer from "../components/PageContainer";
import { generateXianyuPackage, listListings } from "../api/channels";
import type { ChannelListingRow } from "../api/types";

export default function ChannelsPage() {
  const [rows, setRows] = useState<ChannelListingRow[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [page, setPage] = useState(1);
  const pageSize = 50;
  const [form] = Form.useForm();
  const [generating, setGenerating] = useState(false);
  const [markdown, setMarkdown] = useState("");
  const [json, setJson] = useState("");

  const load = useCallback(async (p = page) => {
    setLoading(true);
    try {
      const res = await listListings({
        limit: pageSize,
        offset: (p - 1) * pageSize,
      });
      setRows(res.data);
      setTotal(res.meta?.total ?? 0);
    } catch {
      message.error("Failed to load listings");
    } finally {
      setLoading(false);
    }
  }, [page]);

  useEffect(() => { load(page); }, [page]);

  const onGenerate = async (values: { variant_id: number; total_cost_cny?: number }) => {
    setGenerating(true);
    try {
      const res = await generateXianyuPackage(values);
      setMarkdown(res.data.markdown);
      setJson(JSON.stringify(res.data.json, null, 2));
      message.success("Package generated");
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { message?: string } } })?.response?.data?.message;
      message.error(msg || "Generation failed");
    } finally {
      setGenerating(false);
    }
  };

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
    message.success("Copied to clipboard");
  };

  const columns: ColumnsType<ChannelListingRow> = [
    { title: "ID", dataIndex: "id", width: 60 },
    { title: "Variant", dataIndex: "variant_id", width: 80 },
    { title: "Channel", dataIndex: "channel_type", width: 100 },
    {
      title: "Status",
      dataIndex: "listing_status",
      width: 100,
      render: (s: string) => (
        <Tag color={s === "published" ? "green" : "blue"}>{s}</Tag>
      ),
    },
    {
      title: "External ID",
      dataIndex: "external_item_id",
      ellipsis: true,
      render: (v: string | null) => v || "—",
    },
  ];

  return (
    <PageContainer title="Channels" subtitle="Generate Xianyu listings and manage marketplace items">
      <Card title="Generate Xianyu Package" bordered={false} style={{ marginBottom: 24 }}>
        <Form form={form} layout="inline" onFinish={onGenerate}>
          <Form.Item name="variant_id" rules={[{ required: true }]}>
            <InputNumber placeholder="Variant ID" min={1} />
          </Form.Item>
          <Form.Item name="total_cost_cny">
            <InputNumber placeholder="Cost (CNY, optional)" min={0} step={0.01} />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" loading={generating}>
              Generate
            </Button>
          </Form.Item>
        </Form>
      </Card>

      {(markdown || json) && (
        <Card bordered={false} style={{ marginBottom: 24 }}>
          <Tabs
            items={[
              {
                key: "md",
                label: "Markdown",
                children: (
                  <>
                    <Button
                      size="small"
                      icon={<CopyOutlined />}
                      onClick={() => copyToClipboard(markdown)}
                      style={{ marginBottom: 8 }}
                    >
                      Copy
                    </Button>
                    <pre
                      style={{
                        background: "#f6f8fa",
                        padding: 16,
                        borderRadius: 8,
                        maxHeight: 400,
                        overflow: "auto",
                        fontSize: 13,
                        lineHeight: 1.6,
                      }}
                    >
                      {markdown}
                    </pre>
                  </>
                ),
              },
              {
                key: "json",
                label: "JSON",
                children: (
                  <>
                    <Button
                      size="small"
                      icon={<CopyOutlined />}
                      onClick={() => copyToClipboard(json)}
                      style={{ marginBottom: 8 }}
                    >
                      Copy
                    </Button>
                    <pre
                      style={{
                        background: "#f6f8fa",
                        padding: 16,
                        borderRadius: 8,
                        maxHeight: 400,
                        overflow: "auto",
                        fontSize: 13,
                        lineHeight: 1.6,
                      }}
                    >
                      {json}
                    </pre>
                  </>
                ),
              },
            ]}
          />
        </Card>
      )}

      <Card bordered={false}>
        <Table<ChannelListingRow>
          rowKey="id"
          columns={columns}
          dataSource={rows}
          loading={loading}
          pagination={{
            current: page,
            pageSize,
            total,
            showSizeChanger: false,
            showTotal: (t) => `${t} listings`,
            onChange: (p) => setPage(p),
          }}
          size="middle"
        />
      </Card>
    </PageContainer>
  );
}
