import { useEffect, useState, useCallback } from "react";
import {
  Button,
  Card,
  DatePicker,
  Form,
  Input,
  InputNumber,
  Table,
  message,
} from "antd";
import type { ColumnsType } from "antd/es/table";
import PageContainer from "../components/PageContainer";
import { listRates, upsertRate } from "../api/rates";
import type { RateRow } from "../api/types";

export default function RatesPage() {
  const [rows, setRows] = useState<RateRow[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [page, setPage] = useState(1);
  const pageSize = 50;
  const [form] = Form.useForm();

  const load = useCallback(async (p = page) => {
    setLoading(true);
    try {
      const res = await listRates({
        limit: pageSize,
        offset: (p - 1) * pageSize,
      });
      setRows(res.data);
      setTotal(res.meta?.total ?? 0);
    } catch {
      message.error("Failed to load rates");
    } finally {
      setLoading(false);
    }
  }, [page]);

  useEffect(() => { load(page); }, [page]);

  const onSubmit = async (values: { rate_date: unknown; base_currency: string; rate: number }) => {
    setSubmitting(true);
    try {
      const dateObj = values.rate_date as { format: (f: string) => string };
      await upsertRate({
        rate_date: dateObj.format("YYYY-MM-DD"),
        base_currency: values.base_currency,
        rate: values.rate,
      });
      message.success("Rate saved");
      form.resetFields();
      load(1);
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { message?: string } } })?.response?.data?.message;
      message.error(msg || "Save failed");
    } finally {
      setSubmitting(false);
    }
  };

  const columns: ColumnsType<RateRow> = [
    { title: "Date", dataIndex: "rate_date", width: 120 },
    { title: "Base", dataIndex: "base_currency", width: 80 },
    { title: "Quote", dataIndex: "quote_currency", width: 80 },
    {
      title: "Rate",
      dataIndex: "rate",
      width: 120,
      align: "right",
      render: (v: string) => Number(v).toFixed(4),
    },
    { title: "Source", dataIndex: "source", width: 100 },
  ];

  return (
    <PageContainer title="Exchange Rates" subtitle="Manage daily FX rates for cost calculations">
      <Card title="Add / Update Rate" bordered={false} style={{ marginBottom: 24 }}>
        <Form form={form} layout="inline" onFinish={onSubmit}>
          <Form.Item name="rate_date" rules={[{ required: true }]}>
            <DatePicker />
          </Form.Item>
          <Form.Item name="base_currency" rules={[{ required: true }]} initialValue="USD">
            <Input placeholder="Base (e.g. USD)" style={{ width: 100 }} />
          </Form.Item>
          <Form.Item name="rate" rules={[{ required: true }]}>
            <InputNumber placeholder="Rate" min={0} step={0.0001} style={{ width: 140 }} />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" loading={submitting}>
              Save Rate
            </Button>
          </Form.Item>
        </Form>
      </Card>

      <Card bordered={false}>
        <Table<RateRow>
          rowKey="id"
          columns={columns}
          dataSource={rows}
          loading={loading}
          pagination={{
            current: page,
            pageSize,
            total,
            showSizeChanger: false,
            showTotal: (t) => `${t} rates`,
            onChange: (p) => setPage(p),
          }}
          size="middle"
        />
      </Card>
    </PageContainer>
  );
}
