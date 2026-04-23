import { Card, Statistic } from "antd";
import type { ReactNode } from "react";

interface StatCardProps {
  title: string;
  value: string | number;
  prefix?: ReactNode;
  suffix?: string;
  loading?: boolean;
  valueStyle?: React.CSSProperties;
}

export default function StatCard({
  title,
  value,
  prefix,
  suffix,
  loading,
  valueStyle,
}: StatCardProps) {
  return (
    <Card bordered={false} style={{ height: "100%" }}>
      <Statistic
        title={title}
        value={value}
        prefix={prefix}
        suffix={suffix}
        loading={loading}
        valueStyle={valueStyle}
      />
    </Card>
  );
}
