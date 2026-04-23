import { useEffect, useState, useCallback } from "react";
import { Button, Card, Table, Tag, Progress, Space, message } from "antd";
import { ReloadOutlined, CheckOutlined, CloseOutlined } from "@ant-design/icons";
import type { ColumnsType } from "antd/es/table";
import PageContainer from "../components/PageContainer";
import { listCandidates, resolveCandidate } from "../api/matcher";
import type { MatchCandidateRow } from "../api/types";

const tierColor: Record<string, string> = {
  strong_upc: "green",
  strong_sku_prefix: "blue",
  semantic: "orange",
};

export default function MatcherPage() {
  const [rows, setRows] = useState<MatchCandidateRow[]>([]);
  const [loading, setLoading] = useState(false);
  const [resolvingId, setResolvingId] = useState<number | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await listCandidates();
      setRows(res.data);
    } catch {
      message.error("Failed to load candidates");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const onResolve = async (id: number, accept: boolean) => {
    setResolvingId(id);
    try {
      await resolveCandidate(id, accept);
      message.success(accept ? "Match accepted" : "Match rejected");
      load();
    } catch {
      message.error("Resolve failed");
    } finally {
      setResolvingId(null);
    }
  };

  const columns: ColumnsType<MatchCandidateRow> = [
    { title: "ID", dataIndex: "id", width: 60 },
    { title: "Source Variant", dataIndex: "source_variant_id", width: 120 },
    { title: "Target Product", dataIndex: "target_logical_product_id", width: 130 },
    {
      title: "Confidence",
      dataIndex: "confidence_score",
      width: 180,
      render: (v: number) => (
        <Progress
          percent={Math.round(v)}
          size="small"
          status={v >= 90 ? "success" : v >= 70 ? "normal" : "exception"}
          style={{ minWidth: 100 }}
        />
      ),
    },
    {
      title: "Tier",
      dataIndex: "match_tier",
      width: 130,
      render: (t: string) => (
        <Tag color={tierColor[t] || "default"}>{t}</Tag>
      ),
    },
    {
      title: "Status",
      dataIndex: "status",
      width: 100,
      render: (s: string) => (
        <Tag color={s === "pending" ? "blue" : s === "accepted" ? "green" : "red"}>
          {s}
        </Tag>
      ),
    },
    {
      title: "Actions",
      width: 160,
      render: (_, row) =>
        row.status === "pending" ? (
          <Space>
            <Button
              size="small"
              type="primary"
              icon={<CheckOutlined />}
              loading={resolvingId === row.id}
              onClick={() => onResolve(row.id, true)}
            >
              Accept
            </Button>
            <Button
              size="small"
              danger
              icon={<CloseOutlined />}
              loading={resolvingId === row.id}
              onClick={() => onResolve(row.id, false)}
            >
              Reject
            </Button>
          </Space>
        ) : null,
    },
  ];

  return (
    <PageContainer
      title="Entity Matcher"
      subtitle="Review and resolve variant-to-product match candidates"
      extra={
        <Button icon={<ReloadOutlined />} onClick={load} loading={loading}>
          Refresh
        </Button>
      }
    >
      <Card bordered={false}>
        <Table<MatchCandidateRow>
          rowKey="id"
          columns={columns}
          dataSource={rows}
          loading={loading}
          pagination={{ pageSize: 20, showTotal: (t) => `${t} candidates` }}
          size="middle"
          scroll={{ x: 800 }}
        />
      </Card>
    </PageContainer>
  );
}
