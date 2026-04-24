import { useEffect, useState } from 'react';
import {
  Table,
  Tag,
  Select,
  DatePicker,
  Button,
  Drawer,
  Descriptions,
  Empty,
  message,
  Space,
  Typography,
} from 'antd';
import type { ColumnsType } from 'antd/es/table';
import { logsApi, schemesApi } from '../../services/api';

const { RangePicker } = DatePicker;
const { Title } = Typography;

interface SyncLog {
  id: number;
  scheme_id: string;
  scheme_name: string;
  status: string;
  form_instance_ids: string;
  error_message: string;
  duration_ms: number;
  request_params: string;
  kingdee_response: string;
  created_at: string;
}

interface SchemeOption {
  id: string;
  name: string;
}

const statusMap: Record<string, { color: string; label: string }> = {
  success: { color: 'green', label: '成功' },
  failed: { color: 'red', label: '失败' },
  error: { color: 'orange', label: '异常' },
};

export default function LogsPage() {
  const [logs, setLogs] = useState<SyncLog[]>([]);
  const [schemes, setSchemes] = useState<SchemeOption[]>([]);
  const [loading, setLoading] = useState(true);
  const [pagination, setPagination] = useState({ current: 1, pageSize: 20, total: 0 });
  const [filters, setFilters] = useState<Record<string, unknown>>({});
  const [detailLog, setDetailLog] = useState<SyncLog | null>(null);
  const [drawerOpen, setDrawerOpen] = useState(false);

  useEffect(() => {
    fetchSchemes();
  }, []);

  useEffect(() => {
    fetchLogs();
  }, [pagination.current, filters]);

  const fetchSchemes = async () => {
    try {
      const res = await schemesApi.list();
      setSchemes((res.data || []).map((s: any) => ({ id: s.id, name: s.name })));
    } catch {
      // Non-critical: scheme filter will be empty
    }
  };

  const fetchLogs = async () => {
    setLoading(true);
    try {
      const params: Record<string, unknown> = {
        page: pagination.current,
        page_size: pagination.pageSize,
        ...filters,
      };
      const res = await logsApi.list(params);
      const data = res.data;
      setLogs(data.items || data || []);
      if (data.total !== undefined) {
        setPagination((prev) => ({ ...prev, total: data.total }));
      }
    } catch {
      message.error('操作失败，请稍后重试');
    } finally {
      setLoading(false);
    }
  };

  const handleViewDetail = async (log: SyncLog) => {
    try {
      const res = await logsApi.get(log.id);
      setDetailLog(res.data);
      setDrawerOpen(true);
    } catch {
      // Fallback to list data
      setDetailLog(log);
      setDrawerOpen(true);
    }
  };

  const handleFilterChange = (key: string, value: unknown) => {
    setFilters((prev) => {
      const next = { ...prev };
      if (value === undefined || value === null || value === '') {
        delete next[key];
      } else {
        next[key] = value;
      }
      return next;
    });
    setPagination((prev) => ({ ...prev, current: 1 }));
  };

  const handleDateChange = (_: unknown, dateStrings: [string, string]) => {
    if (dateStrings[0] && dateStrings[1]) {
      setFilters((prev) => ({ ...prev, date_from: dateStrings[0], date_to: dateStrings[1] }));
    } else {
      setFilters((prev) => {
        const next = { ...prev };
        delete next.date_from;
        delete next.date_to;
        return next;
      });
    }
    setPagination((prev) => ({ ...prev, current: 1 }));
  };

  const columns: ColumnsType<SyncLog> = [
    {
      title: 'ID',
      dataIndex: 'id',
      key: 'id',
      width: 60,
    },
    {
      title: '方案名称',
      dataIndex: 'scheme_name',
      key: 'scheme_name',
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 80,
      render: (status: string) => {
        const cfg = statusMap[status] || { color: 'default', label: status };
        return <Tag color={cfg.color}>{cfg.label}</Tag>;
      },
    },
    {
      title: '表单实例',
      dataIndex: 'form_instance_ids',
      key: 'form_instance_ids',
      ellipsis: true,
      width: 180,
    },
    {
      title: '错误信息',
      dataIndex: 'error_message',
      key: 'error_message',
      ellipsis: true,
      width: 200,
      render: (text: string) =>
        text && text.length > 50 ? `${text.substring(0, 50)}...` : text || '-',
    },
    {
      title: '耗时(ms)',
      dataIndex: 'duration_ms',
      key: 'duration_ms',
      width: 100,
      render: (v: number) => (v != null ? v : '-'),
    },
    {
      title: '时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 180,
    },
    {
      title: '操作',
      key: 'actions',
      width: 80,
      render: (_, record) => (
        <Button type="link" size="small" onClick={() => handleViewDetail(record)}>
          详情
        </Button>
      ),
    },
  ];

  return (
    <div>
      <Title level={4} style={{ marginBottom: 16 }}>
        同步日志
      </Title>

      {/* Filter bar */}
      <Space style={{ marginBottom: 16 }} wrap>
        <Select
          placeholder="选择方案"
          allowClear
          style={{ width: 200 }}
          onChange={(v) => handleFilterChange('scheme_id', v)}
          options={schemes.map((s) => ({ label: s.name, value: s.id }))}
        />
        <Select
          placeholder="状态"
          allowClear
          style={{ width: 120 }}
          onChange={(v) => handleFilterChange('status', v)}
          options={[
            { label: '全部', value: '' },
            { label: '成功', value: 'success' },
            { label: '失败', value: 'failed' },
            { label: '异常', value: 'error' },
          ]}
        />
        <RangePicker onChange={handleDateChange} />
      </Space>

      <Table<SyncLog>
        dataSource={logs}
        columns={columns}
        rowKey="id"
        loading={loading}
        pagination={{
          current: pagination.current,
          pageSize: pagination.pageSize,
          total: pagination.total,
          showSizeChanger: false,
          onChange: (page) => setPagination((prev) => ({ ...prev, current: page })),
        }}
        locale={{
          emptyText: (
            <Empty
              description={
                <>
                  <p style={{ color: '#999', marginBottom: 4 }}>暂无同步日志</p>
                  <p style={{ color: '#999', fontSize: 12 }}>
                    同步日志在宜搭连接器触发中间件后自动生成。
                  </p>
                </>
              }
            />
          ),
        }}
      />

      {/* Detail drawer */}
      <Drawer
        title="同步详情"
        width={600}
        open={drawerOpen}
        onClose={() => setDrawerOpen(false)}
      >
        {detailLog && (
          <Descriptions column={1} bordered size="small">
            <Descriptions.Item label="方案名称">
              {detailLog.scheme_name}
            </Descriptions.Item>
            <Descriptions.Item label="状态">
              <Tag
                color={statusMap[detailLog.status]?.color || 'default'}
              >
                {statusMap[detailLog.status]?.label || detailLog.status}
              </Tag>
            </Descriptions.Item>
            <Descriptions.Item label="耗时">
              {detailLog.duration_ms != null ? `${detailLog.duration_ms} ms` : '-'}
            </Descriptions.Item>
            <Descriptions.Item label="错误信息">
              {detailLog.error_message || '-'}
            </Descriptions.Item>
            <Descriptions.Item label="请求参数">
              <pre
                style={{
                  margin: 0,
                  maxHeight: 200,
                  overflow: 'auto',
                  fontSize: 12,
                  background: '#f5f5f5',
                  padding: 8,
                  borderRadius: 4,
                }}
              >
                {detailLog.request_params
                  ? JSON.stringify(
                      typeof detailLog.request_params === 'string'
                        ? JSON.parse(detailLog.request_params)
                        : detailLog.request_params,
                      null,
                      2
                    )
                  : '-'}
              </pre>
            </Descriptions.Item>
            <Descriptions.Item label="金蝶响应">
              <pre
                style={{
                  margin: 0,
                  maxHeight: 200,
                  overflow: 'auto',
                  fontSize: 12,
                  background: '#f5f5f5',
                  padding: 8,
                  borderRadius: 4,
                }}
              >
                {detailLog.kingdee_response
                  ? JSON.stringify(
                      typeof detailLog.kingdee_response === 'string'
                        ? JSON.parse(detailLog.kingdee_response)
                        : detailLog.kingdee_response,
                      null,
                      2
                    )
                  : '-'}
              </pre>
            </Descriptions.Item>
            <Descriptions.Item label="时间">
              {detailLog.created_at}
            </Descriptions.Item>
          </Descriptions>
        )}
      </Drawer>
    </div>
  );
}
