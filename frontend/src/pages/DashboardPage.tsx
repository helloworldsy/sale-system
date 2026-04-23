import { useEffect, useState } from "react";
import { Row, Col, Card, Typography, Tag, Alert } from "antd";
import {
  CheckCircleOutlined,
  CloudOutlined,
  ShoppingOutlined,
  BellOutlined,
} from "@ant-design/icons";
import PageContainer from "../components/PageContainer";
import StatCard from "../components/StatCard";
import { getHealth } from "../api/system";
import { listVariants } from "../api/variants";
import { listPurchases } from "../api/purchases";
import { listAlertRules } from "../api/alerts";

export default function DashboardPage() {
  const [dbStatus, setDbStatus] = useState<string>("loading");
  const [variantCount, setVariantCount] = useState(0);
  const [purchaseCount, setPurchaseCount] = useState(0);
  const [alertCount, setAlertCount] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const [health, variants, purchases, alerts] = await Promise.allSettled([
          getHealth(),
          listVariants({ limit: 1 }),
          listPurchases({ limit: 1 }),
          listAlertRules(),
        ]);
        setDbStatus(
          health.status === "fulfilled" ? health.value.data.database : "error",
        );
        if (variants.status === "fulfilled") {
          setVariantCount(variants.value.meta?.total ?? 0);
        }
        if (purchases.status === "fulfilled") {
          setPurchaseCount(purchases.value.meta?.total ?? 0);
        }
        if (alerts.status === "fulfilled") {
          setAlertCount(
            alerts.value.data.filter((r) => r.is_active).length,
          );
        }
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  return (
    <PageContainer
      title="Dashboard"
      subtitle="System overview and quick stats"
    >
      {dbStatus === "error" && (
        <Alert
          message="Database connectivity issue detected"
          type="error"
          showIcon
          style={{ marginBottom: 24 }}
        />
      )}
      <Row gutter={[16, 16]}>
        <Col xs={24} sm={12} lg={6}>
          <StatCard
            title="Database"
            value={dbStatus === "ok" ? "Connected" : dbStatus}
            prefix={<CheckCircleOutlined />}
            loading={loading}
            valueStyle={{ color: dbStatus === "ok" ? "#2e7d32" : "#c62828" }}
          />
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <StatCard
            title="Monitored Variants"
            value={variantCount}
            prefix={<CloudOutlined />}
            loading={loading}
          />
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <StatCard
            title="Purchase Orders"
            value={purchaseCount}
            prefix={<ShoppingOutlined />}
            loading={loading}
          />
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <StatCard
            title="Active Alert Rules"
            value={alertCount}
            prefix={<BellOutlined />}
            loading={loading}
          />
        </Col>
      </Row>

      <Card
        title="Quick Start"
        bordered={false}
        style={{ marginTop: 24 }}
      >
        <Typography.Paragraph>
          <Tag color="green">1</Tag> Set your admin API token in the header
          to authenticate with the backend.
        </Typography.Paragraph>
        <Typography.Paragraph>
          <Tag color="green">2</Tag> Navigate to <strong>Variants</strong> to
          add product URLs for monitoring.
        </Typography.Paragraph>
        <Typography.Paragraph>
          <Tag color="green">3</Tag> Configure <strong>Alert Rules</strong> to
          get Telegram notifications on price drops.
        </Typography.Paragraph>
        <Typography.Paragraph>
          <Tag color="green">4</Tag> Record purchases in{" "}
          <strong>Purchases</strong>, track stock in{" "}
          <strong>Inventory</strong>, and generate Xianyu listings in{" "}
          <strong>Channels</strong>.
        </Typography.Paragraph>
      </Card>
    </PageContainer>
  );
}
