import type { ThemeConfig } from "antd";

const theme: ThemeConfig = {
  token: {
    colorPrimary: "#2e7d32",
    colorSuccess: "#43a047",
    colorWarning: "#ef6c00",
    colorError: "#c62828",
    colorInfo: "#1565c0",
    borderRadius: 8,
    fontFamily:
      "-apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', Roboto, 'Helvetica Neue', sans-serif",
    fontSize: 14,
    colorBgLayout: "#f5f5f0",
    colorBgContainer: "#ffffff",
  },
  components: {
    Layout: {
      siderBg: "#1b3a1b",
      headerBg: "#ffffff",
      bodyBg: "#f5f5f0",
    },
    Menu: {
      darkItemBg: "#1b3a1b",
      darkSubMenuItemBg: "#152e15",
      darkItemSelectedBg: "#2e7d32",
      darkItemHoverBg: "#244724",
    },
    Card: {
      borderRadiusLG: 12,
    },
    Table: {
      borderRadiusLG: 8,
    },
    Button: {
      borderRadius: 6,
    },
  },
};

export default theme;
