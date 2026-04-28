import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  Card,
  Form,
  Input,
  InputNumber,
  Button,
  Select,
  Space,
  Divider,
  Typography,
  Tag,
  Modal,
  Popconfirm,
  message,
  Empty,
} from 'antd';
import {
  HolderOutlined,
  PlusOutlined,
  MinusCircleOutlined,
  DownOutlined,
  UpOutlined,
  DeleteOutlined,
  ThunderboltOutlined,
  ExperimentOutlined,
} from '@ant-design/icons';
import { DndContext, closestCenter } from '@dnd-kit/core';
import {
  SortableContext,
  verticalListSortingStrategy,
  useSortable,
} from '@dnd-kit/sortable';
import { CSS } from '@dnd-kit/utilities';
import type { DragEndEvent } from '@dnd-kit/core';
import { schemesApi } from '../../services/api';

const { Title, Text } = Typography;

// Badge colors per UI-SPEC
const TRIGGER_BADGES: Record<string, { color: string; label: string }> = {
  yida_trigger: { color: 'blue', label: '宜搭触发' },
  kingdee_webhook: { color: 'purple', label: '金蝶回调' },
  kingdee_query: { color: 'cyan', label: '金蝶查询' },
  yida_query: { color: 'green', label: '宜搭查询' },
};

const TARGET_BADGES: Record<string, { color: string; label: string }> = {
  kingdee_api: { color: 'blue', label: '金蝶API' },
  yida_writeback: { color: 'green', label: '宜搭回写' },
};

interface SchemeStep {
  id: string;
  scheme_id: string;
  step_order: number;
  name: string;
  trigger_type: string;
  target_type: string;
  target_api_path: string;
  field_mapping: Record<string, string>;
  response_mapping: Record<string, string>;
  constant_fields: Record<string, string>;
  retry_count: number;
  timeout_seconds: number;
  subform_component_id: string;
  entry_id_yida_field: string;
  entry_constant_fields: Record<string, string>;   // D-19
  entry_org_fields: Record<string, string>;         // D-20
  extra_headers: Record<string, string>;             // D-21
  http_method: string;                                // D-22
}

/** Convert Record<string, string> to Form.List array format */
function recordToList(obj: Record<string, string> | undefined): { key: string; value: string }[] {
  if (!obj || typeof obj !== 'object') return [];
  return Object.entries(obj).map(([key, value]) => ({ key, value }));
}

/** Convert Form.List array to Record<string, string> */
function listToRecord(list: { key: string; value: string }[] | undefined): Record<string, string> {
  if (!list) return {};
  const result: Record<string, string> = {};
  for (const item of list) {
    if (item.key && item.value) {
      result[item.key] = item.value;
    }
  }
  return result;
}

function SortableStepCard({
  step,
  expanded,
  onToggle,
  onDelete,
  onNameChange,
  children,
}: {
  step: SchemeStep;
  expanded: boolean;
  onToggle: () => void;
  onDelete: () => void;
  onNameChange: (name: string) => void;
  children?: React.ReactNode;
}) {
  const { attributes, listeners, setNodeRef, transform, transition } = useSortable({ id: step.id });
  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
    marginBottom: 0,
  };

  const triggerBadge = TRIGGER_BADGES[step.trigger_type] || { color: 'default', label: step.trigger_type };
  const targetBadge = TARGET_BADGES[step.target_type] || { color: 'default', label: step.target_type };

  return (
    <div ref={setNodeRef} style={style}>
      <Card
        size="small"
        style={{
          borderLeft: expanded ? '3px solid #1677ff' : '3px solid transparent',
          cursor: 'default',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          {/* Drag handle */}
          <span
            {...attributes}
            {...listeners}
            style={{ cursor: 'grab', color: '#999', fontSize: 16, touchAction: 'none' }}
          >
            <HolderOutlined />
          </span>

          {/* Step name (inline editable) */}
          <Input
            value={step.name}
            onChange={(e) => onNameChange(e.target.value)}
            onClick={(e) => e.stopPropagation()}
            style={{ width: 180, border: 'none', borderBottom: expanded ? '1px solid #1677ff' : '1px solid transparent', borderRadius: 0, padding: '0 2px' }}
            placeholder="步骤名称"
          />

          {/* Type badges */}
          <Space size={4}>
            <Tag color={triggerBadge.color} style={{ margin: 0 }}>{triggerBadge.label}</Tag>
            <Tag color={targetBadge.color} style={{ margin: 0 }}>{targetBadge.label}</Tag>
          </Space>

          {/* Spacer */}
          <div style={{ flex: 1 }} />

          {/* Expand/collapse + delete */}
          <Space size={4}>
            <Button
              type="text"
              size="small"
              icon={expanded ? <UpOutlined /> : <DownOutlined />}
              onClick={onToggle}
            />
            <Popconfirm
              title={`确定删除步骤「${step.name}」？该步骤的字段映射配置将一并删除。`}
              onConfirm={onDelete}
              okText="确定"
              cancelText="取消"
            >
              <Button type="text" size="small" danger icon={<DeleteOutlined />} />
            </Popconfirm>
          </Space>
        </div>
      </Card>

      {/* Expanded config panel */}
      {expanded && children}
    </div>
  );
}

export default function StepsPage() {
  const [steps, setSteps] = useState<SchemeStep[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [expandedStep, setExpandedStep] = useState<string | null>(null);
  const [testModalVisible, setTestModalVisible] = useState(false);
  const [testResult, setTestResult] = useState<any>(null);
  const [testLoading, setTestLoading] = useState(false);
  const [formInstanceId, setFormInstanceId] = useState('');
  const [schemeName, setSchemeName] = useState('');
  const [singleTestStepIndex, setSingleTestStepIndex] = useState<number | null>(null);
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();

  useEffect(() => {
    if (id) fetchData(id);
  }, [id]);

  const fetchData = async (schemeId: string) => {
    setLoading(true);
    try {
      const [stepsRes, schemeRes] = await Promise.all([
        schemesApi.getSteps(schemeId),
        schemesApi.get(schemeId),
      ]);
      setSteps(stepsRes.data || []);
      setSchemeName(schemeRes.data?.name || '');
    } catch {
      message.error('操作失败，请稍后重试');
    } finally {
      setLoading(false);
    }
  };

  const addStep = () => {
    const newStep: SchemeStep = {
      id: `temp_${Date.now()}`,
      scheme_id: id || '',
      step_order: steps.length,
      name: '新步骤',
      trigger_type: 'yida_trigger',
      target_type: 'kingdee_api',
      target_api_path: '',
      field_mapping: {},
      response_mapping: {},
      constant_fields: {},
      retry_count: 3,
      timeout_seconds: 30,
      subform_component_id: '',
      entry_id_yida_field: '',
      entry_constant_fields: {},    // D-19
      entry_org_fields: {},          // D-20
      extra_headers: {},              // D-21
      http_method: 'POST',            // D-22
    };
    const updated = [...steps, newStep];
    setSteps(updated);
    setExpandedStep(newStep.id);
  };

  const removeStep = (stepId: string) => {
    const updated = steps
      .filter((s) => s.id !== stepId)
      .map((s, i) => ({ ...s, step_order: i }));
    setSteps(updated);
    if (expandedStep === stepId) setExpandedStep(null);
  };

  const updateStep = (stepId: string, patch: Partial<SchemeStep>) => {
    setSteps((prev) =>
      prev.map((s) => (s.id === stepId ? { ...s, ...patch } : s))
    );
  };

  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event;
    if (!over || active.id === over.id) return;

    const oldIndex = steps.findIndex((s) => s.id === active.id);
    const newIndex = steps.findIndex((s) => s.id === over.id);
    if (oldIndex === -1 || newIndex === -1) return;

    const reordered = [...steps];
    const [moved] = reordered.splice(oldIndex, 1);
    reordered.splice(newIndex, 0, moved);
    setSteps(reordered.map((s, i) => ({ ...s, step_order: i })));
  };

  const handleSave = async () => {
    // Validate target_api_path for kingdee_api steps
    for (const s of steps) {
      if (s.target_type === 'kingdee_api' && !s.target_api_path.trim()) {
        message.error(`步骤「${s.name || '未命名'}」的目标 API 路径不能为空`);
        return;
      }
    }
    setSaving(true);
    try {
      await schemesApi.updateSteps(id!, {
        steps: steps.map((s, i) => ({
          ...s,
          step_order: i,
        })),
      });
      message.success('步骤链保存成功');
    } catch {
      message.error('操作失败，请稍后重试');
    } finally {
      setSaving(false);
    }
  };

  const handleTestFlow = async () => {
    setTestLoading(true);
    setTestModalVisible(true);
    setSingleTestStepIndex(null);
    setTestResult(null);
    try {
      const data: Record<string, unknown> = {};
      if (formInstanceId) data.form_instance_id = formInstanceId;
      const res = await schemesApi.testFlow(id!, data);
      setTestResult(res.data);
    } catch (err: any) {
      setTestResult({ error: err.response?.data?.detail || err.message || '测试失败' });
    } finally {
      setTestLoading(false);
    }
  };

  const handleTestSingleStep = async (stepIndex: number) => {
    setTestLoading(true);
    setTestModalVisible(true);
    setSingleTestStepIndex(stepIndex);
    setTestResult(null);
    try {
      const data: Record<string, unknown> = { step_index: stepIndex };
      if (formInstanceId) data.form_instance_id = formInstanceId;
      const res = await schemesApi.previewMapping(id!, data);
      setTestResult(res.data);
    } catch (err: any) {
      setTestResult({ error: err.response?.data?.detail || err.message || '测试失败' });
    } finally {
      setTestLoading(false);
    }
  };

  const renderStepConfig = (step: SchemeStep) => (
    <Card
      size="small"
      style={{ marginLeft: 32, marginTop: 4, borderLeft: '2px solid #d9d9d9' }}
    >
      <Form layout="vertical" size="small">
        {/* Step name */}
        <Form.Item label="步骤名称" required>
          <Input
            value={step.name}
            onChange={(e) => updateStep(step.id, { name: e.target.value })}
            placeholder="步骤名称"
          />
        </Form.Item>

        {/* Trigger + Target type */}
        <Space style={{ display: 'flex', marginBottom: 16 }} align="start">
          <Form.Item label="触发类型" style={{ marginBottom: 0 }}>
            <Select
              value={step.trigger_type}
              onChange={(val) => updateStep(step.id, { trigger_type: val })}
              style={{ width: 160 }}
            >
              {Object.entries(TRIGGER_BADGES).map(([key, { label }]) => (
                <Select.Option key={key} value={key}>{label}</Select.Option>
              ))}
            </Select>
          </Form.Item>
          <Form.Item label="目标类型" style={{ marginBottom: 0 }}>
            <Select
              value={step.target_type}
              onChange={(val) => updateStep(step.id, { target_type: val })}
              style={{ width: 160 }}
            >
              {Object.entries(TARGET_BADGES).map(([key, { label }]) => (
                <Select.Option key={key} value={key}>{label}</Select.Option>
              ))}
            </Select>
          </Form.Item>
        </Space>

        {/* API 配置 */}
        <Divider style={{ fontSize: 13 }}>API 配置</Divider>
        {step.target_type === 'kingdee_api' && (
          <Form.Item label="目标 API 路径" required>
            <Input
              value={step.target_api_path}
              onChange={(e) => updateStep(step.id, { target_api_path: e.target.value })}
              placeholder=""
            />
          </Form.Item>
        )}
        <Form.Item label="HTTP 方法">
          <Select
            value={step.http_method || 'POST'}
            onChange={(val) => updateStep(step.id, { http_method: val })}
            style={{ width: 160 }}
          >
            <Select.Option value="POST">POST</Select.Option>
            <Select.Option value="GET">GET</Select.Option>
            <Select.Option value="PUT">PUT</Select.Option>
            <Select.Option value="PATCH">PATCH</Select.Option>
            <Select.Option value="DELETE">DELETE</Select.Option>
          </Select>
        </Form.Item>

        {/* Field mappings */}
        <Divider style={{ fontSize: 13 }}>字段映射</Divider>
        <FieldMappingList
          items={recordToList(step.field_mapping)}
          onChange={(items) => updateStep(step.id, { field_mapping: listToRecord(items) })}
          keyPlaceholder="金蝶字段名"
          valuePlaceholder="宜搭组件 ID"
        />

        {/* Response field extraction (D-24) */}
        <Divider style={{ fontSize: 13 }}>响应字段提取</Divider>
        <FieldMappingList
          items={recordToList(step.response_mapping)}
          onChange={(items) => updateStep(step.id, { response_mapping: listToRecord(items) })}
          keyPlaceholder="输出名称"
          valuePlaceholder="字段路径 (如 data.billno)"
          keyLabel="输出名称"
          valueLabel="字段路径"
        />

        {/* Constant fields */}
        <Divider style={{ fontSize: 13 }}>固定字段</Divider>
        <FieldMappingList
          items={recordToList(step.constant_fields)}
          onChange={(items) => updateStep(step.id, { constant_fields: listToRecord(items) })}
          keyPlaceholder="字段名"
          valuePlaceholder="固定值"
        />

        {/* 明细行固定字段 (D-19, kingdee_api only) */}
        {step.target_type === 'kingdee_api' && (
          <>
            <Divider style={{ fontSize: 13 }}>明细行固定字段</Divider>
            <FieldMappingList
              items={recordToList(step.entry_constant_fields)}
              onChange={(items) => updateStep(step.id, { entry_constant_fields: listToRecord(items) })}
              keyPlaceholder="字段名"
              valuePlaceholder="固定值"
              addButtonText="添加固定字段"
            />
          </>
        )}

        {/* 组织字段映射 (D-20, kingdee_api only) */}
        {step.target_type === 'kingdee_api' && (
          <>
            <Divider style={{ fontSize: 13 }}>组织字段映射</Divider>
            <FieldMappingList
              items={recordToList(step.entry_org_fields)}
              onChange={(items) => updateStep(step.id, { entry_org_fields: listToRecord(items) })}
              keyPlaceholder="明细行字段名"
              valuePlaceholder="组织编号值来源"
              addButtonText="添加组织字段"
            />
          </>
        )}

        {/* 自定义请求头 (D-21, kingdee_api only) */}
        {step.target_type === 'kingdee_api' && (
          <>
            <Divider style={{ fontSize: 13 }}>自定义请求头</Divider>
            <FieldMappingList
              items={recordToList(step.extra_headers)}
              onChange={(items) => updateStep(step.id, { extra_headers: listToRecord(items) })}
              keyPlaceholder="Header 名称"
              valuePlaceholder="Header 值"
              addButtonText="添加请求头"
            />
          </>
        )}

        {/* Retry and timeout */}
        <Divider style={{ fontSize: 13 }}>高级设置</Divider>
        <Space style={{ display: 'flex', marginBottom: 16 }} align="start">
          <Form.Item label="重试次数" style={{ marginBottom: 0 }}>
            <InputNumber
              min={0}
              max={10}
              value={step.retry_count}
              onChange={(val) => updateStep(step.id, { retry_count: val ?? 3 })}
            />
          </Form.Item>
          <Form.Item label="超时(秒)" style={{ marginBottom: 0 }}>
            <InputNumber
              min={5}
              max={300}
              value={step.timeout_seconds}
              onChange={(val) => updateStep(step.id, { timeout_seconds: val ?? 30 })}
            />
          </Form.Item>
        </Space>

        {/* Subform config */}
        <Space style={{ display: 'flex', marginBottom: 16 }} align="start">
          <Form.Item label="子表单组件 ID" style={{ marginBottom: 0 }}>
            <Input
              value={step.subform_component_id}
              onChange={(e) => updateStep(step.id, { subform_component_id: e.target.value })}
              placeholder="子表单组件标识"
              style={{ width: 220 }}
            />
          </Form.Item>
          <Form.Item label="明细行 ID 字段" style={{ marginBottom: 0 }}>
            <Input
              value={step.entry_id_yida_field}
              onChange={(e) => updateStep(step.id, { entry_id_yida_field: e.target.value })}
              placeholder="用于关联明细行"
              style={{ width: 220 }}
            />
          </Form.Item>
        </Space>

        {/* Test single step */}
        <Form.Item>
          <Button
            icon={<ExperimentOutlined />}
            onClick={() => handleTestSingleStep(step.step_order)}
          >
            测试此步骤
          </Button>
        </Form.Item>
      </Form>
    </Card>
  );

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
        <div>
          <Title level={4} style={{ margin: 0 }}>步骤链配置</Title>
          {schemeName && <Text type="secondary">{schemeName}</Text>}
        </div>
        <Space>
          <Button onClick={() => navigate('/schemes')}>返回方案列表</Button>
        </Space>
      </div>

      <Card loading={loading}>
        {steps.length === 0 && !loading ? (
          <Empty
            description={
              <>
                <p style={{ color: '#999', marginBottom: 4 }}>暂无步骤</p>
                <p style={{ color: '#999', fontSize: 12 }}>
                  点击「添加步骤」创建工作流的第一个步骤。
                </p>
              </>
            }
          >
            <Button type="primary" icon={<PlusOutlined />} onClick={addStep}>
              添加步骤
            </Button>
          </Empty>
        ) : (
          <>
            <DndContext collisionDetection={closestCenter} onDragEnd={handleDragEnd}>
              <SortableContext items={steps.map((s) => s.id)} strategy={verticalListSortingStrategy}>
                {steps.map((step, index) => (
                  <div key={step.id}>
                    <SortableStepCard
                      step={step}
                      expanded={expandedStep === step.id}
                      onToggle={() => setExpandedStep(expandedStep === step.id ? null : step.id)}
                      onDelete={() => removeStep(step.id)}
                      onNameChange={(name) => updateStep(step.id, { name })}
                    >
                      {renderStepConfig(step)}
                    </SortableStepCard>
                    {/* Connector line between steps */}
                    {index < steps.length - 1 && (
                      <div style={{ borderLeft: '2px solid #d9d9d9', height: 16, marginLeft: 20 }} />
                    )}
                  </div>
                ))}
              </SortableContext>
            </DndContext>

            {/* Add step button */}
            <div style={{ marginTop: 16 }}>
              <Button
                type="dashed"
                onClick={addStep}
                icon={<PlusOutlined />}
                block
              >
                添加步骤
              </Button>
            </div>
          </>
        )}

        {/* Action bar */}
        {steps.length > 0 && (
          <div style={{ marginTop: 24, borderTop: '1px solid #f0f0f0', paddingTop: 16, display: 'flex', justifyContent: 'space-between' }}>
            <Button type="primary" onClick={handleSave} loading={saving}>
              保存步骤链
            </Button>
            <Button icon={<ThunderboltOutlined />} onClick={handleTestFlow}>
              全流程测试
            </Button>
          </div>
        )}
      </Card>

      {/* Test Modal */}
      <Modal
        title={singleTestStepIndex !== null ? `测试步骤 #${singleTestStepIndex + 1}` : '全流程测试'}
        open={testModalVisible}
        onCancel={() => setTestModalVisible(false)}
        footer={[
          <Button key="close" onClick={() => setTestModalVisible(false)}>
            关闭
          </Button>,
        ]}
        width={640}
      >
        <div style={{ marginBottom: 12 }}>
          <Input
            placeholder="表单实例 ID (可选，用于真实数据测试)"
            value={formInstanceId}
            onChange={(e) => setFormInstanceId(e.target.value)}
            style={{ width: '100%' }}
          />
        </div>
        {testLoading ? (
          <div style={{ textAlign: 'center', padding: 24 }}>
            <Text type="secondary">测试执行中...</Text>
          </div>
        ) : testResult ? (
          <div
            style={{
              border: testResult.error ? '2px solid #ff4d4f' : '2px solid #52c41a',
              borderRadius: 6,
              padding: 12,
              background: '#fafafa',
            }}
          >
            <Text strong style={{ color: testResult.error ? '#ff4d4f' : '#52c41a', display: 'block', marginBottom: 8 }}>
              {testResult.error ? `测试失败：${testResult.error}` : '测试通过'}
            </Text>
            <pre style={{ fontSize: 12, maxHeight: 400, overflow: 'auto', margin: 0 }}>
              {JSON.stringify(testResult, null, 2)}
            </pre>
          </div>
        ) : null}
      </Modal>
    </div>
  );
}

/** Reusable key-value pair editor for field mapping lists */
function FieldMappingList({
  items,
  onChange,
  keyPlaceholder = '字段名',
  valuePlaceholder = '字段值',
  keyLabel,
  valueLabel,
  addButtonText,
}: {
  items: { key: string; value: string }[];
  onChange: (items: { key: string; value: string }[]) => void;
  keyPlaceholder?: string;
  valuePlaceholder?: string;
  keyLabel?: string;
  valueLabel?: string;
  addButtonText?: string;
}) {
  const addItem = () => {
    onChange([...items, { key: '', value: '' }]);
  };

  const removeItem = (index: number) => {
    const updated = items.filter((_, i) => i !== index);
    onChange(updated);
  };

  const updateItem = (index: number, field: 'key' | 'value', val: string) => {
    const updated = items.map((item, i) =>
      i === index ? { ...item, [field]: val } : item
    );
    onChange(updated);
  };

  return (
    <div>
      {items.length === 0 ? (
        <Text type="secondary" style={{ fontSize: 12 }}>暂无配置</Text>
      ) : (
        items.map((item, index) => (
          <Space key={index} style={{ display: 'flex', marginBottom: 8 }} align="baseline">
            <Input
              value={item.key}
              onChange={(e) => updateItem(index, 'key', e.target.value)}
              placeholder={keyLabel || keyPlaceholder}
              style={{ width: 180 }}
            />
            <Input
              value={item.value}
              onChange={(e) => updateItem(index, 'value', e.target.value)}
              placeholder={valueLabel || valuePlaceholder}
              style={{ width: 240 }}
            />
            <MinusCircleOutlined onClick={() => removeItem(index)} style={{ color: '#999' }} />
          </Space>
        ))
      )}
      <Form.Item style={{ marginBottom: 0 }}>
        <Button
          type="dashed"
          onClick={addItem}
          icon={<PlusOutlined />}
          size="small"
        >
          {addButtonText || (keyLabel ? '添加响应字段' : '添加映射')}
        </Button>
      </Form.Item>
    </div>
  );
}
