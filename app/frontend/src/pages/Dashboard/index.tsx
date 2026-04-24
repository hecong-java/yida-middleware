import { useEffect, useState } from 'react';
import { Row, Col, Card, Statistic, Typography, Empty, Table } from 'antd';
import {
  AppstoreOutlined,
  SyncOutlined,
  CheckCircleOutlined,
  CloseCircleOutlined,
} from '@ant-design/icons';
import { dashboardApi } from '../../services/api';

const { Title } = Typography;

interface DashboardStats {
  total_schemes: number;
  total_syncs_24h: number;
  success_rate_24h: number;
  failed_syncs_24h: number;
  recent_failures: Array<{
    id: number;
    scheme_name: string;
    error_message: string;
    created_at: string;
  }>;
}

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchStats();
  }, []);

  const fetchStats = async () => {
    try {
      const res = await dashboardApi.getStats();
      setStats(res.data);
    } catch {
      // Stats load failure is non-critical, dashboard shows empty state
    } finally {
      setLoading(false);
    }
  };

  const failureColumns = [
    {
      title: '方案名称',
      dataIndex: 'scheme_name',
      key: 'scheme_name',
    },
    {
      title: '错误信息',
      dataIndex: 'error_message',
      key: 'error_message',
      render: (text: string) =>
        text && text.length > 50 ? `${text.substring(0, 50)}...` : text,
    },
    {
      title: '时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 180,
    },
  ];

  return (
    <div>
      <Title level={4} style={{ marginBottom: 24 }}>
        仪表板
      </Title>
      <Row gutter={[16, 16]}>
        <Col xs={24} sm={12} lg={6}>
          <Card loading={loading}>
            <Statistic
              title="活跃方案"
              value={stats?.total_schemes ?? 0}
              prefix={<AppstoreOutlined />}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card loading={loading}>
            <Statistic
              title="24h 同步次数"
              value={stats?.total_syncs_24h ?? 0}
              prefix={<SyncOutlined />}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card loading={loading}>
            <Statistic
              title="24h 成功率"
              value={stats?.success_rate_24h ?? 0}
              suffix="%"
              prefix={<CheckCircleOutlined />}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card loading={loading}>
            <Statistic
              title="24h 失败次数"
              value={stats?.failed_syncs_24h ?? 0}
              valueStyle={{ color: '#FF4D4F' }}
              prefix={<CloseCircleOutlined />}
            />
          </Card>
        </Col>
      </Row>

      <Card
        title="最近失败记录"
        style={{ marginTop: 24 }}
        loading={loading}
      >
        {stats?.recent_failures && stats.recent_failures.length > 0 ? (
          <Table
            dataSource={stats.recent_failures}
            columns={failureColumns}
            rowKey="id"
            pagination={false}
            size="small"
          />
        ) : (
          <Empty
            description={
              <>
                <Empty description={null} />
                <p style={{ color: '#999', marginBottom: 4 }}>
                  暂无同步记录
                </p>
                <p style={{ color: '#999', fontSize: 12 }}>
                  当宜搭连接器触发中间件后，同步记录会显示在这里。
                </p>
              </>
            }
          />
        )}
      </Card>
    </div>
  );
}
