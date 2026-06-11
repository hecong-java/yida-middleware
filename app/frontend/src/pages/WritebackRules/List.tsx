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
import { writebackRulesApi, type WritebackRule, type YidaComponent, type WritebackLog } from '../../services/api';

const { Text } = Typography;

interface SourceRow {
  yidaField: string;          // 源 (YiDa) componentId
  kingdeeTargets: string[];   // 1:N 目标 (Kingdee) field names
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
  const [mappingRows, setMappingRows] = useState<SourceRow[]>([]);
  const [logModalVisible, setLogModalVisible] = useState(false);
  const [logs, setLogs] = useState<WritebackLog[]>([]);
  const [loadingLogs, setLoadingLogs] = useState(false);

  const rowsToRecord = (rows: SourceRow[]): Record<string, string[]> => {
    const out: Record<string, string[]> = {};
    for (const r of rows) {
      if (r.yidaField && r.kingdeeTargets.some(t => t)) {
        const targets = r.kingdeeTargets.filter(t => t);
        if (targets.length > 0) {
          out[r.yidaField] = targets;
        }
      }
    }
    return out;
  };

  const recordToRows = (rec: Record<string, string[]> | undefined): SourceRow[] => {
    if (!rec || typeof rec !== 'object') return [];
    return Object.entries(rec)
      .filter(([k]) => k)
      .map(([k, v]) => ({
        yidaField: k,
        kingdeeTargets: Array.isArray(v) ? v : [v as unknown as string],
      }));
  };

  const addSourceRow = () => {
    setMappingRows((prev) => [...prev, { yidaField: '', kingdeeTargets: [''] }]);
  };
  const removeSourceRow = (idx: number) => {
    setMappingRows((prev) => prev.filter((_, i) => i !== idx));
  };
  const updateSourceField = (idx: number, yidaField: string) => {
    setMappingRows((prev) =>
      prev.map((r, i) => (i === idx ? { ...r, yidaField } : r))
    );
  };
  const addTargetToRow = (idx: number) => {
    setMappingRows((prev) =>
      prev.map((r, i) => (i === idx ? { ...r, kingdeeTargets: [...r.kingdeeTargets, ''] } : r))
    );
  };
  const removeTargetFromRow = (idx: number, targetIdx: number) => {
    setMappingRows((prev) =>
      prev.map((r, i) =>
        i === idx ? { ...r, kingdeeTargets: r.kingdeeTargets.filter((_, ti) => ti !== targetIdx) } : r
      )
    );
  };
  const updateTargetInRow = (idx: number, targetIdx: number, value: string) => {
    setMappingRows((prev) =>
      prev.map((r, i) =>
        i === idx
          ? { ...r, kingdeeTargets: r.kingdeeTargets.map((t, ti) => (ti === targetIdx ? value : t)) }
          : r
      )
    );
  };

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
    setMappingRows([]);
    setComponents([]);
    setModalVisible(true);
  };

  const handleEdit = async (rule: WritebackRule) => {
    setEditingRule(rule);
    setMappingRows(recordToRows(rule.field_mapping_json));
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
        field_mapping_json: rowsToRecord(mappingRows),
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
          <Divider titlePlacement="left">基本信息</Divider>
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
          <Divider titlePlacement="left">宜搭配置</Divider>
          <Form.Item
            name="yida_app_type"
            label="宜搭应用类型"
            rules={[{ required: true, message: '请输入宜搭应用类型' }]}
          >
            <Input placeholder="如 APP_JX3DWAXYI0OT9S1UKRW7" />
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

          {/* Section 3: 字段映射 (Phase 9 sub-table row UI per D-03) */}
          <Divider titlePlacement="left">字段映射</Divider>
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
            {displayComponents.length > 0 && (
              <Text type="secondary" style={{ marginLeft: 12, fontSize: 12 }}>
                已加载 {displayComponents.length} 个组件
              </Text>
            )}
            {mappingRows.length > 0 && (
              <Text type="secondary" style={{ marginLeft: 12, fontSize: 12 }}>
                字段总数: {mappingRows.reduce((sum, r) => sum + r.kingdeeTargets.filter(t => t).length, 0)}
              </Text>
            )}
          </div>

          {mappingRows.length === 0 ? (
            <div
              style={{
                textAlign: 'center', padding: 24, background: '#fafafa',
                borderRadius: 4, border: '1px dashed #d9d9d9',
              }}
            >
              <FileTextOutlined style={{ fontSize: 24, color: '#ccc', marginBottom: 8, display: 'block' }} />
              <Text type="secondary" style={{ fontSize: 12 }}>
                点击「+ 添加源字段」配置第一个映射
              </Text>
            </div>
          ) : (
            <Space direction="vertical" style={{ width: '100%' }} size={8}>
              {mappingRows.map((row, idx) => (
                <Card
                  key={idx}
                  size="small"
                  style={{ background: '#fafafa' }}
                  title={
                    <Space>
                      <Text strong>源字段 #{idx + 1}</Text>
                      {row.yidaField && (
                        <Tag color="blue">{row.kingdeeTargets.filter(t => t).length} 个目标</Tag>
                      )}
                    </Space>
                  }
                  extra={
                    <Popconfirm
                      title="删除该源字段及其所有目标映射？"
                      onConfirm={() => removeSourceRow(idx)}
                      okText="确定"
                      cancelText="取消"
                    >
                      <Button type="link" size="small" danger icon={<DeleteOutlined />}>
                        删除源字段
                      </Button>
                    </Popconfirm>
                  }
                >
                  <Form.Item label="宜搭字段" style={{ marginBottom: 12 }}>
                    <Select
                      showSearch
                      value={row.yidaField || undefined}
                      onChange={(v) => updateSourceField(idx, v)}
                      placeholder="选择宜搭组件ID"
                      optionFilterProp="value"
                      style={{ width: '100%' }}
                      filterOption={(input, option) =>
                        (option?.value as string).toLowerCase().includes(input.toLowerCase()) ||
                        (option?.label as string || '').toLowerCase().includes(input.toLowerCase())
                      }
                      options={displayComponents.map(c => ({
                        value: c.fieldId,
                        label: c.label,
                      }))}
                    />
                  </Form.Item>

                  <Text type="secondary" style={{ fontSize: 12, display: 'block', marginBottom: 6 }}>
                    金蝶目标字段 ({row.kingdeeTargets.length}):
                  </Text>

                  {row.kingdeeTargets.map((target, targetIdx) => (
                    <Space key={targetIdx} style={{ display: 'flex', marginBottom: 6 }} align="baseline">
                      <Input
                        value={target}
                        onChange={(e) => updateTargetInRow(idx, targetIdx, e.target.value)}
                        placeholder={`目标字段 #${targetIdx + 1}`}
                        style={{ width: 240 }}
                      />
                      <Button
                        type="text"
                        size="small"
                        icon={<DeleteOutlined />}
                        onClick={() => removeTargetFromRow(idx, targetIdx)}
                        aria-label={`删除目标字段 #${targetIdx + 1}`}
                      />
                    </Space>
                  ))}

                  <Button
                    type="dashed"
                    size="small"
                    icon={<PlusOutlined />}
                    onClick={() => addTargetToRow(idx)}
                    style={{ marginTop: 4 }}
                  >
                    添加目标字段
                  </Button>
                </Card>
              ))}
            </Space>
          )}

          <div style={{ marginTop: 12 }}>
            <Button
              type="dashed"
              icon={<PlusOutlined />}
              onClick={addSourceRow}
              block
            >
              添加源字段
            </Button>
          </div>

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