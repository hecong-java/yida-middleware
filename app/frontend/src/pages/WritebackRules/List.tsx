import { useEffect, useState } from 'react';
import {
  Button,
  Table,
  Tag,
  Popconfirm,
  message,
  Input,
  Space,
  Empty,
  Modal,
  Form,
  Select,
  Switch,
  Typography,
  Tooltip,
  Divider,
  Card,
} from 'antd';
import {
  PlusOutlined,
  CopyOutlined,
  ReloadOutlined,
  FileTextOutlined,
  DeleteOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import api from '../../services/api';

const { Text } = Typography;

// API functions
const writebackRulesApi = {
  list: () => api.get('/writeback-rules'),
  get: (id: string) => api.get(`/writeback-rules/${id}`),
  create: (data: Record<string, unknown>) => api.post('/writeback-rules', data),
  update: (id: string, data: Record<string, unknown>) => api.put(`/writeback-rules/${id}`, data),
  delete: (id: string) => api.delete(`/writeback-rules/${id}`),
  getLogs: (id: string) => api.get(`/writeback-rules/${id}/logs`),
  syncComponents: (id: string) => api.post(`/writeback-rules/${id}/sync-components`),
  getComponents: (id: string) => api.get(`/writeback-rules/${id}/components`),
};

interface WritebackRule {
  id: string;
  name: string;
  yida_app_type: string;
  yida_form_uuid: string;
  yida_system_token: string;
  yida_user_id: string;
  webhook_token: string;
  webhook_url: string;
  field_mapping_json: Record<string, string>;
  component_cache_json: Record<string, unknown>;
  is_active: boolean;
  log_count: number;
  created_at: string;
  updated_at: string;
}

interface YidaComponent {
  fieldId: string;
  label: string;
  componentName: string;
  parentId?: string;
  _removed?: boolean;
}

interface WritebackLog {
  id: number;
  rule_id: string;
  form_instance_id: string;
  updated_fields: Record<string, string>;
  api_response: unknown;
  status: string;
  triggered_at: string;
}

const statusTagColor = (status: string) => {
  if (status === 'success') return 'green';
  if (status === 'failed') return 'red';
  return 'orange';
};

export default function WritebackRulesListPage() {
  const [rules, setRules] = useState<WritebackRule[]>([]);
  const [loading, setLoading] = useState(true);
  const [modalVisible, setModalVisible] = useState(false);
  const [editingRule, setEditingRule] = useState<WritebackRule | null>(null);
  const [form] = Form.useForm();
  const [saving, setSaving] = useState(false);
  const [components, setComponents] = useState<YidaComponent[]>([]);
  const [loadingComponents, setLoadingComponents] = useState(false);
  const [fieldMappings, setFieldMappings] = useState<Record<string, string>>({});
  const [logModalVisible, setLogModalVisible] = useState(false);
  const [logs, setLogs] = useState<WritebackLog[]>([]);
  const [loadingLogs, setLoadingLogs] = useState(false);

  useEffect(() => {
    fetchRules();
  }, []);

  const fetchRules = async () => {
    setLoading(true);
    try {
      const res = await writebackRulesApi.list();
      setRules(res.data || []);
    } catch {
      message.error('操作失败，请稍后重试');
    } finally {
      setLoading(false);
    }
  };

  const handleCreate = () => {
    setEditingRule(null);
    form.resetFields();
    setFieldMappings({});
    setComponents([]);
    setModalVisible(true);
  };

  const handleEdit = async (rule: WritebackRule) => {
    setEditingRule(rule);
    setFieldMappings(rule.field_mapping_json || {});
    // Load form values
    form.setFieldsValue({
      name: rule.name,
      yida_app_type: rule.yida_app_type,
      yida_form_uuid: rule.yida_form_uuid,
      yida_system_token: rule.yida_system_token,
      yida_user_id: rule.yida_user_id,
      is_active: rule.is_active,
    });
    setModalVisible(true);
    // Load cached components
    await loadComponents(rule.id);
  };

  const handleSave = async () => {
    try {
      const values = await form.validateFields();
      setSaving(true);
      const data = {
        ...values,
        field_mapping_json: fieldMappings,
      };
      if (editingRule) {
        await writebackRulesApi.update(editingRule.id, data);
        message.success('规则更新成功');
      } else {
        await writebackRulesApi.create(data);
        message.success('规则创建成功');
      }
      setModalVisible(false);
      fetchRules();
    } catch {
      // Form validation error shown by Antd
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await writebackRulesApi.delete(id);
      message.success('规则已禁用');
      fetchRules();
    } catch {
      message.error('操作失败，请稍后重试');
    }
  };

  const handleSyncComponents = async () => {
    if (!editingRule?.id) {
      message.warning('请先保存规则后再同步组件');
      return;
    }
    setLoadingComponents(true);
    try {
      // Sync first
      await writebackRulesApi.syncComponents(editingRule.id);
      // Then load
      await loadComponents(editingRule.id);
      message.success('组件同步成功');
    } catch {
      message.error('组件同步失败，请检查宜搭配置是否正确');
    } finally {
      setLoadingComponents(false);
    }
  };

  const loadComponents = async (ruleId: string) => {
    try {
      const res = await writebackRulesApi.getComponents(ruleId);
      const cache = res.data;
      if (Array.isArray(cache?.components)) {
        const filtered = cache.components.filter(
          (c: YidaComponent) => !c._removed && c.fieldId
        );
        setComponents(filtered);
      }
    } catch {
      setComponents([]);
    }
  };

  const handleViewLogs = async (rule: WritebackRule) => {
    setLogModalVisible(true);
    setLoadingLogs(true);
    setLogs([]);
    try {
      const res = await writebackRulesApi.getLogs(rule.id);
      setLogs(res.data || []);
    } catch {
      message.error('日志加载失败');
      setLogs([]);
    } finally {
      setLoadingLogs(false);
    }
  };

  const updateFieldMapping = (fieldId: string, value: string) => {
    setFieldMappings((prev) => {
      const next = { ...prev };
      if (value.trim()) {
        next[fieldId] = value.trim();
      } else {
        delete next[fieldId];
      }
      return next;
    });
  };

  // Display non-TableField components as main fields for mapping
  const displayComponents = components.filter(
    (c) => c.componentName !== 'TableField' && c.fieldId
  );

  const columns: ColumnsType<WritebackRule> = [
    {
      title: '规则名称',
      dataIndex: 'name',
      key: 'name',
    },
    {
      title: '宜搭表单 UUID',
      dataIndex: 'yida_form_uuid',
      key: 'yida_form_uuid',
      ellipsis: true,
    },
    {
      title: '回调地址',
      dataIndex: 'webhook_url',
      key: 'webhook_url',
      width: 300,
      render: (url: string) => (
        <Space size="small">
          <Text
            code
            style={{ fontSize: 11, maxWidth: 180, overflow: 'hidden', textOverflow: 'ellipsis', display: 'inline-block' }}
          >
            {url}
          </Text>
          <Tooltip title="复制回调地址">
            <Button
              type="link"
              size="small"
              icon={<CopyOutlined />}
              onClick={() => {
                const baseUrl = window.location.origin;
                navigator.clipboard.writeText(baseUrl + url);
                message.success('已复制到剪贴板');
              }}
            />
          </Tooltip>
        </Space>
      ),
    },
    {
      title: '状态',
      dataIndex: 'is_active',
      key: 'is_active',
      width: 80,
      render: (active: boolean) =>
        active ? <Tag color="green">启用</Tag> : <Tag color="red">停用</Tag>,
    },
    {
      title: '日志数',
      dataIndex: 'log_count',
      key: 'log_count',
      width: 80,
      render: (count: number) => count ?? 0,
    },
    {
      title: '更新时间',
      dataIndex: 'updated_at',
      key: 'updated_at',
      width: 180,
    },
    {
      title: '操作',
      key: 'actions',
      width: 200,
      render: (_, record) => (
        <Space size="small">
          <Button type="link" size="small" onClick={() => handleEdit(record)}>
            编辑
          </Button>
          <Button type="link" size="small" onClick={() => handleViewLogs(record)}>
            日志
          </Button>
          <Popconfirm
            title={`确定禁用规则「${record.name}」？`}
            onConfirm={() => handleDelete(record.id)}
            okText="确定"
            cancelText="取消"
          >
            <Button type="link" size="small" danger>
              删除
            </Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  const logColumns: ColumnsType<WritebackLog> = [
    {
      title: '触发时间',
      dataIndex: 'triggered_at',
      key: 'triggered_at',
      width: 180,
    },
    {
      title: '表单实例ID',
      dataIndex: 'form_instance_id',
      key: 'form_instance_id',
      ellipsis: true,
      width: 200,
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 100,
      render: (status: string) => <Tag color={statusTagColor(status)}>{status}</Tag>,
    },
    {
      title: '更新字段',
      dataIndex: 'updated_fields',
      key: 'updated_fields',
      ellipsis: true,
      render: (fields: Record<string, string>) => {
        const entries = Object.entries(fields || {});
        if (entries.length === 0) return '-';
        return (
          <Tooltip
            title={
              <pre style={{ margin: 0, fontSize: 11 }}>
                {JSON.stringify(fields, null, 2)}
              </pre>
            }
          >
            <Text style={{ fontSize: 12 }}>
              {entries.map(([k, v]) => `${k}: ${v}`).join(', ')}
            </Text>
          </Tooltip>
        );
      },
    },
    {
      title: 'API响应',
      dataIndex: 'api_response',
      key: 'api_response',
      ellipsis: true,
      render: (resp: unknown) => {
        if (!resp) return '-';
        const preview = typeof resp === 'string' ? resp : JSON.stringify(resp).slice(0, 60);
        return (
          <Tooltip
            title={
              <pre style={{ margin: 0, fontSize: 11, maxWidth: 400 }}>
                {JSON.stringify(resp, null, 2)}
              </pre>
            }
          >
            <Text style={{ fontSize: 12, color: '#666' }}>{preview}...</Text>
          </Tooltip>
        );
      },
    },
  ];

  return (
    <div>
      {/* Top bar */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: 16,
        }}
      >
        <Input.Search
          placeholder="搜索规则名称"
          allowClear
          style={{ width: 300 }}
          onSearch={(value) => {
            if (!value) { fetchRules(); return; }
            setRules(rules.filter((r) => r.name.includes(value)));
          }}
          onChange={(e) => {
            if (!e.target.value) fetchRules();
          }}
        />
        <Button type="primary" icon={<PlusOutlined />} onClick={handleCreate}>
          新建规则
        </Button>
      </div>

      {/* Table */}
      <Table<WritebackRule>
        dataSource={rules}
        columns={columns}
        rowKey="id"
        loading={loading}
        pagination={false}
        locale={{
          emptyText: (
            <Empty
              description={
                <>
                  <p style={{ color: '#999', marginBottom: 4 }}>暂无回写规则</p>
                  <p style={{ color: '#999', fontSize: 12 }}>
                    点击「新建规则」创建您的第一个宜搭表单回写规则。
                  </p>
                </>
              }
            />
          ),
        }}
      />

      {/* Create/Edit Modal */}
      <Modal
        title={editingRule ? '编辑回写规则' : '新建回写规则'}
        open={modalVisible}
        onCancel={() => setModalVisible(false)}
        onOk={handleSave}
        okText={saving ? '保存中...' : '保存'}
        cancelText="取消"
        width={760}
        confirmLoading={saving}
        destroyOnClose
      >
        <Form form={form} layout="vertical">
          {/* Section 1: 基本信息 */}
          <Divider orientation="left">基本信息</Divider>
          <Form.Item
            name="name"
            label="规则名称"
            rules={[{ required: true, message: '请输入规则名称' }]}
          >
            <Input placeholder="请输入规则名称" />
          </Form.Item>
          <Form.Item
            name="is_active"
            label="启用状态"
            valuePropName="checked"
            initialValue={true}
          >
            <Switch checkedChildren="启用" unCheckedChildren="停用" />
          </Form.Item>

          {/* Section 2: 宜搭配置 */}
          <Divider orientation="left">宜搭配置</Divider>
          <Form.Item
            name="yida_app_type"
            label="宜搭应用类型"
            rules={[{ required: true, message: '请选择应用类型' }]}
          >
            <Select placeholder="请选择应用类型">
              <Select.Option value="LCAP">LCAP</Select.Option>
              <Select.Option value="COMPONENT">COMPONENT</Select.Option>
            </Select>
          </Form.Item>
          <Form.Item
            name="yida_form_uuid"
            label="宜搭表单 UUID"
            rules={[{ required: true, message: '请输入表单UUID' }]}
          >
            <Input placeholder="请输入宜搭表单UUID" />
          </Form.Item>
          <Form.Item
            name="yida_system_token"
            label="宜搭系统 Token"
            rules={[{ required: true, message: '请输入系统Token' }]}
          >
            <Input.Password placeholder="请输入宜搭系统Token" />
          </Form.Item>
          <Form.Item
            name="yida_user_id"
            label="宜搭用户 ID"
            rules={[{ required: true, message: '请输入用户ID' }]}
          >
            <Input placeholder="请输入宜搭用户ID" />
          </Form.Item>

          {/* Section 3: 字段映射 */}
          <Divider orientation="left">字段映射</Divider>
          <Text type="secondary" style={{ fontSize: 12, display: 'block', marginBottom: 8 }}>
            审批通过后，中间件将根据以下映射更新宜搭表单字段。保存后点击「同步宜搭组件」获取字段列表。
          </Text>

          <div style={{ marginBottom: 12 }}>
            <Button
              icon={<ReloadOutlined />}
              loading={loadingComponents}
              onClick={handleSyncComponents}
              disabled={!editingRule?.id}
            >
              同步宜搭组件
            </Button>
            {components.length > 0 && (
              <Text type="secondary" style={{ marginLeft: 12, fontSize: 12 }}>
                已加载 {components.length} 个组件
              </Text>
            )}
          </div>

          {/* Dual-column field mapping UI (D-12) */}
          {displayComponents.length > 0 ? (
            <Card size="small" style={{ background: '#fafafa' }}>
              {/* Column headers */}
              <div
                style={{
                  display: 'flex',
                  fontWeight: 500,
                  fontSize: 12,
                  color: '#666',
                  marginBottom: 8,
                  padding: '0 8px',
                }}
              >
                <div style={{ width: 160, flexShrink: 0 }}>宜搭字段</div>
                <div style={{ flex: 1, padding: '0 8px' }}>字段ID</div>
                <div style={{ width: 180, flexShrink: 0 }}>固定值</div>
              </div>
              {displayComponents.map((comp) => (
                <div
                  key={comp.fieldId}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    marginBottom: 8,
                    padding: '4px 8px',
                    background: '#fff',
                    borderRadius: 4,
                    border: '1px solid #f0f0f0',
                  }}
                >
                  <div style={{ width: 160, flexShrink: 0, fontSize: 12 }}>
                    <Tooltip title={comp.label}>
                      <span
                        style={{
                          overflow: 'hidden',
                          textOverflow: 'ellipsis',
                          whiteSpace: 'nowrap',
                          display: 'block',
                        }}
                      >
                        {comp.label}
                      </span>
                    </Tooltip>
                  </div>
                  <div
                    style={{
                      flex: 1,
                      fontSize: 11,
                      color: '#999',
                      fontFamily: 'monospace',
                      padding: '0 8px',
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                      whiteSpace: 'nowrap',
                    }}
                  >
                    {comp.fieldId}
                  </div>
                  <div style={{ width: 180, flexShrink: 0 }}>
                    <Input
                      size="small"
                      placeholder="固定值"
                      value={fieldMappings[comp.fieldId] || ''}
                      onChange={(e) => updateFieldMapping(comp.fieldId, e.target.value)}
                    />
                  </div>
                </div>
              ))}
            </Card>
          ) : (
            <div
              style={{
                textAlign: 'center',
                padding: 24,
                background: '#fafafa',
                borderRadius: 4,
                border: '1px dashed #d9d9d9',
              }}
            >
              <FileTextOutlined
                style={{ fontSize: 24, color: '#ccc', marginBottom: 8, display: 'block' }}
              />
              <Text type="secondary" style={{ fontSize: 12 }}>
                {editingRule?.id
                  ? '点击「同步宜搭组件」获取字段列表'
                  : '保存后将自动加载组件'}
              </Text>
            </div>
          )}

          {/* Webhook URL display for existing rules */}
          {editingRule && (
            <div style={{ marginTop: 16, padding: 12, background: '#f5f5f5', borderRadius: 4 }}>
              <Text type="secondary" style={{ fontSize: 12 }}>
                回调地址：
                <Text
                  code
                  copyable={{ text: window.location.origin + editingRule.webhook_url }}
                  style={{ marginLeft: 4 }}
                >
                  {window.location.origin + editingRule.webhook_url}
                </Text>
                <Button
                  type="link"
                  size="small"
                  icon={<CopyOutlined />}
                  onClick={() => {
                    navigator.clipboard.writeText(
                      window.location.origin + editingRule.webhook_url
                    );
                    message.success('已复制到剪贴板');
                  }}
                  style={{ marginLeft: 8 }}
                />
              </Text>
            </div>
          )}
        </Form>
      </Modal>

      {/* Log Viewer Modal */}
      <Modal
        title="回写日志"
        open={logModalVisible}
        onCancel={() => setLogModalVisible(false)}
        footer={[
          <Button key="close" onClick={() => setLogModalVisible(false)}>
            关闭
          </Button>,
        ]}
        width={900}
      >
        <Table<WritebackLog>
          dataSource={logs}
          columns={logColumns}
          rowKey="id"
          loading={loadingLogs}
          pagination={{ pageSize: 10 }}
          locale={{
            emptyText: (
              <Empty description={<Text type="secondary">暂无回写日志</Text>} />
            ),
          }}
        />
      </Modal>
    </div>
  );
}