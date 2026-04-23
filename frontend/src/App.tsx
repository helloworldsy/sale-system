import { useState, type ReactNode } from "react";
import { Layout, Menu, Input, Button, Space, message } from "antd";
import {
  CloudOutlined,
  ShoppingOutlined,
  StockOutlined,
  LinkOutlined,
  MergeCellsOutlined,
  DollarOutlined,
  BellOutlined,
  HomeOutlined,
  LockOutlined,
  BarChartOutlined,
} from "@ant-design/icons";
import { Link, Navigate, Route, Routes, useLocation } from "react-router-dom";
import DashboardPage from "./pages/DashboardPage";
import VariantsPage from "./pages/VariantsPage";
import PurchasesPage from "./pages/PurchasesPage";
import InventoryPage from "./pages/InventoryPage";
import ChannelsPage from "./pages/ChannelsPage";
import MatcherPage from "./pages/MatcherPage";
import RatesPage from "./pages/RatesPage";
import AlertRulesPage from "./pages/AlertRulesPage";
import NotFoundPage from "./pages/NotFoundPage";

const { Header, Sider, Content } = Layout;

const menuItems = [
  {
    type: "group" as const,
    label: "Overview",
    children: [
      {
        key: "dashboard",
        icon: <HomeOutlined />,
        label: <Link to="/dashboard">Dashboard</Link>,
      },
    ],
  },
  {
    type: "group" as const,
    label: "Monitoring",
    children: [
      {
        key: "variants",
        icon: <CloudOutlined />,
        label: <Link to="/variants">Variants</Link>,
      },
      {
        key: "alerts",
        icon: <BellOutlined />,
        label: <Link to="/alerts">Alert Rules</Link>,
      },
      {
        key: "matcher",
        icon: <MergeCellsOutlined />,
        label: <Link to="/matcher">Matcher</Link>,
      },
    ],
  },
  {
    type: "group" as const,
    label: "Operations",
    children: [
      {
        key: "purchases",
        icon: <ShoppingOutlined />,
        label: <Link to="/purchases">Purchases</Link>,
      },
      {
        key: "inventory",
        icon: <StockOutlined />,
        label: <Link to="/inventory">Inventory</Link>,
      },
      {
        key: "channels",
        icon: <LinkOutlined />,
        label: <Link to="/channels">Channels</Link>,
      },
    ],
  },
  {
    type: "group" as const,
    label: "Settings",
    children: [
      {
        key: "rates",
        icon: <DollarOutlined />,
        label: <Link to="/rates">FX Rates</Link>,
      },
    ],
  },
];

function Shell({ children }: { children: ReactNode }) {
  const location = useLocation();
  const selected = location.pathname.split("/")[1] || "dashboard";

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <Sider
        breakpoint="lg"
        collapsedWidth={0}
        width={220}
        style={{ borderRight: "1px solid rgba(255,255,255,0.06)" }}
      >
        <div
          style={{
            padding: "20px 16px 12px",
            display: "flex",
            alignItems: "center",
            gap: 8,
          }}
        >
          <BarChartOutlined style={{ color: "#4caf50", fontSize: 20 }} />
          <span
            style={{
              color: "#fff",
              fontWeight: 700,
              fontSize: 16,
              letterSpacing: -0.5,
            }}
          >
            GearTracker
          </span>
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[selected]}
          items={menuItems}
          style={{ borderRight: 0 }}
        />
      </Sider>
      <Layout>
        <Header
          style={{
            background: "#fff",
            padding: "0 24px",
            display: "flex",
            alignItems: "center",
            borderBottom: "1px solid #f0f0f0",
            height: 56,
          }}
        >
          <div style={{ flex: 1 }} />
          <TokenSetter />
        </Header>
        <Content style={{ padding: 24, minHeight: 280 }}>
          {children}
        </Content>
      </Layout>
    </Layout>
  );
}

function TokenSetter() {
  const [value, setValue] = useState(localStorage.getItem("admin_token") || "");

  return (
    <Space size="small">
      <LockOutlined style={{ color: "#999" }} />
      <Input.Password
        placeholder="API Token"
        value={value}
        onChange={(e) => setValue(e.target.value)}
        style={{ width: 200 }}
        size="small"
      />
      <Button
        size="small"
        type="primary"
        onClick={() => {
          localStorage.setItem("admin_token", value);
          message.success("Token saved");
        }}
      >
        Save
      </Button>
    </Space>
  );
}

export default function App() {
  return (
    <Shell>
      <Routes>
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/variants" element={<VariantsPage />} />
        <Route path="/purchases" element={<PurchasesPage />} />
        <Route path="/inventory" element={<InventoryPage />} />
        <Route path="/channels" element={<ChannelsPage />} />
        <Route path="/matcher" element={<MatcherPage />} />
        <Route path="/rates" element={<RatesPage />} />
        <Route path="/alerts" element={<AlertRulesPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </Shell>
  );
}
