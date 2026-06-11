import { useEffect, useMemo, useState } from 'react';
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
  Tooltip,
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
  ReloadOutlined,
  ImportOutlined,
  CopyOutlined,
  RightOutlined,
  SnippetsOutlined,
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
  webhook_identifier_field: string;                   // webhook identifier field name
  webhook_identifier_aliases: string[];               // webhook identifier aliases
}

/** YiDa componentName → 中文显示名映射 */
const COMPONENT_TYPE_ZH: Record<string, string> = {
  TextField: '文本',
  TextareaField: '多行文本',
  NumberField: '数字',
  SelectField: '下拉框',
  DateField: '日期',
  EmployeeField: '人员',
  TableField: '明细表',
  SerialNumberField: '流水号',
  AssociationFormField: '关联',
};

/** 结构性组件，不是实际表单字段，不应出现在映射列表中 */
const STRUCTURAL_TYPES = new Set(['Page', 'FormContainer']);

/** YiDa form component definition from the components API */
interface FormComponent {
  fieldId: string;
  label: string;
  componentName: string;
  parentId?: string;
  _removed?: boolean;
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
  const [formComponents, setFormComponents] = useState<FormComponent[]>([]);
  const [syncingComponents, setSyncingComponents] = useState(false);
  // Scheme-level field config
  const [fieldConfig, setFieldConfig] = useState<{
    field_mapping: Record<string, string[]>;
    constant_fields: Record<string, string>;
    entry_constant_fields: Record<string, string>;
    entry_org_fields: Record<string, string>;
    subform_component_id: string;
    entry_id_yida_field: string;
    subtable_field_groups: Record<string, string[] | Record<string, string>>;
  }>({
    field_mapping: {}, constant_fields: {}, entry_constant_fields: {},
    entry_org_fields: {}, subform_component_id: '', entry_id_yida_field: '',
    subtable_field_groups: {},
  });
  const [savingConfig, setSavingConfig] = useState(false);
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();

  useEffect(() => {
    if (id) fetchData(id);
  }, [id]);

  const fetchData = async (schemeId: string) => {
    setLoading(true);
    try {
      const [stepsRes, schemeRes, compRes] = await Promise.all([
        schemesApi.getSteps(schemeId),
        schemesApi.get(schemeId),
        schemesApi.getComponents(schemeId).catch(() => ({ data: {} })),
      ]);
      setSteps(stepsRes.data || []);
      setSchemeName(schemeRes.data?.name || '');
      const sd = schemeRes.data;
      setFieldConfig({
        field_mapping: sd?.field_mapping || {},
        constant_fields: sd?.constant_fields || {},
        entry_constant_fields: sd?.entry_constant_fields || {},
        entry_org_fields: sd?.entry_org_fields || {},
        subform_component_id: sd?.subform_component_id || '',
        entry_id_yida_field: sd?.entry_id_yida_field || '',
        subtable_field_groups: sd?.subtable_field_groups || {},
      });
      const compData = compRes.data;
      if (Array.isArray(compData?.components)) {
        setFormComponents(
          compData.components.filter(
            (c: FormComponent) => !c._removed && c.fieldId && !STRUCTURAL_TYPES.has(c.componentName)
          )
        );
      }
    } catch {
      message.error('操作失败，请稍后重试');
    } finally {
      setLoading(false);
    }
  };

  const syncComponents = async () => {
    if (!id) return;
    setSyncingComponents(true);
    try {
      const res = await schemesApi.syncComponents(id);
      const comps = res.data?.form_components?.components || [];
      const filtered = comps.filter(
        (c: FormComponent) => !c._removed && c.fieldId && !STRUCTURAL_TYPES.has(c.componentName)
      );
      setFormComponents(filtered);
      message.success(`同步成功，共 ${filtered.length} 个组件`);
    } catch {
      message.error('组件同步失败，请检查方案配置和网络');
    } finally {
      setSyncingComponents(false);
    }
  };

  const saveFieldConfig = async () => {
    if (!id) return;
    setSavingConfig(true);
    try {
      // Filter out empty keys from field_mapping before saving
      const cleanMapping: Record<string, string[]> = {};
      for (const [kf, yids] of Object.entries(fieldConfig.field_mapping || {})) {
        if (kf.trim()) cleanMapping[kf] = yids;
      }
      // Filter out empty sub-table groups before saving
      const cleanSubtableGroups: Record<string, string[] | Record<string, string>> = {};
      for (const [name, fields] of Object.entries(fieldConfig.subtable_field_groups || {})) {
        if (Array.isArray(fields)) {
          const filtered = (fields || []).filter((f) => f && f.trim());
          if (name.trim() && filtered.length > 0) {
            cleanSubtableGroups[name.trim()] = filtered;
          }
        } else if (fields && typeof fields === 'object') {
          // Dict format (attachment property mapping): keep non-empty entries
          const filtered: Record<string, string> = {};
          for (const [kdField, prop] of Object.entries(fields)) {
            if (kdField.trim() && prop && prop.trim()) {
              filtered[kdField.trim()] = prop.trim();
            }
          }
          if (name.trim() && Object.keys(filtered).length > 0) {
            cleanSubtableGroups[name.trim()] = filtered;
          }
        }
      }
      await schemesApi.updateFieldConfig(id, {
        ...fieldConfig,
        field_mapping: cleanMapping,
        subtable_field_groups: cleanSubtableGroups,
      });
      message.success('字段配置已保存');
    } catch {
      message.error('保存失败，请稍后重试');
    } finally {
      setSavingConfig(false);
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
      webhook_identifier_field: '',
      webhook_identifier_aliases: [],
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
    // Validate target_api_path for steps that call Kingdee API
    for (const s of steps) {
      const needsPath = s.target_type === 'kingdee_api' || s.trigger_type === 'kingdee_query' || s.trigger_type === 'kingdee_webhook';
      if (needsPath && !s.target_api_path.trim()) {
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

  const renderStepConfig = (step: SchemeStep) => {
    const isKingdee = step.target_type === 'kingdee_api';
    const isKingdeeQuery = step.trigger_type === 'kingdee_query' || step.trigger_type === 'kingdee_webhook';
    const needsApiPath = isKingdee || isKingdeeQuery;

    return (
      <Card
        size="small"
        style={{ marginLeft: 32, marginTop: 4, borderLeft: '2px solid #d9d9d9' }}
      >
        <Form layout="vertical" size="small">
          <Form.Item label="步骤名称" required>
            <Input value={step.name} onChange={(e) => updateStep(step.id, { name: e.target.value })} placeholder="步骤名称" />
          </Form.Item>
          <Space style={{ display: 'flex', marginBottom: 16 }} align="start">
            <Form.Item label="触发类型" style={{ marginBottom: 0 }}>
              <Select value={step.trigger_type} onChange={(val) => updateStep(step.id, { trigger_type: val })} style={{ width: 140 }}>
                {Object.entries(TRIGGER_BADGES).map(([key, { label }]) => (
                  <Select.Option key={key} value={key}>{label}</Select.Option>
                ))}
              </Select>
            </Form.Item>
            <Form.Item label="目标类型" style={{ marginBottom: 0 }}>
              <Select value={step.target_type} onChange={(val) => updateStep(step.id, { target_type: val })} style={{ width: 140 }}>
                {Object.entries(TARGET_BADGES).map(([key, { label }]) => (
                  <Select.Option key={key} value={key}>{label}</Select.Option>
                ))}
              </Select>
            </Form.Item>
            {(isKingdee || isKingdeeQuery) && (
              <Form.Item label="HTTP 方法" style={{ marginBottom: 0 }}>
                <Select value={step.http_method || 'POST'} onChange={(val) => updateStep(step.id, { http_method: val })} style={{ width: 100 }}>
                  <Select.Option value="POST">POST</Select.Option>
                  <Select.Option value="GET">GET</Select.Option>
                  <Select.Option value="PUT">PUT</Select.Option>
                </Select>
              </Form.Item>
            )}
          </Space>
          {needsApiPath && (
            <Form.Item label="目标 API 路径" required>
              <Input value={step.target_api_path} onChange={(e) => updateStep(step.id, { target_api_path: e.target.value })} placeholder="如 pm/pm_purorderbill/add" />
            </Form.Item>
          )}
          {step.trigger_type === 'kingdee_webhook' && (
            <>
              <Divider orientation={'left' as any} style={{ fontSize: 13 }}>Webhook 标识配置</Divider>
              <Text type="secondary" style={{ fontSize: 12, display: 'block', marginBottom: 8 }}>
                配置用于识别和路由 webhook 事件的字段。不同业务类型使用不同的标识字段
                （如采购订单用 billno，销售订单用 salorderno）。留空则使用默认值 billno。
              </Text>
              <Space style={{ display: 'flex', marginBottom: 16 }} align="start">
                <Form.Item label="标识字段名" style={{ marginBottom: 0 }} tooltip="金蝶推送数据中用于标识单据的字段名">
                  <Input
                    value={step.webhook_identifier_field || ''}
                    onChange={(e) => updateStep(step.id, { webhook_identifier_field: e.target.value })}
                    placeholder="billno (默认)"
                    style={{ width: 200 }}
                    allowClear
                  />
                </Form.Item>
                <Form.Item label="备选字段名" style={{ marginBottom: 0 }} tooltip="当主字段名未匹配时，依次尝试这些备选字段名">
                  <Select
                    mode="tags"
                    value={step.webhook_identifier_aliases || []}
                    onChange={(val) => updateStep(step.id, { webhook_identifier_aliases: val })}
                    placeholder="输入备选字段名，回车添加"
                    style={{ minWidth: 280 }}
                    tokenSeparators={[',']}
                    open={false}
                  />
                </Form.Item>
              </Space>
            </>
          )}
          {isKingdeeQuery && (
            <>
              <Divider orientation={'left' as any} style={{ fontSize: 13 }}>查询参数映射</Divider>
              <Text type="secondary" style={{ fontSize: 12, display: 'block', marginBottom: 4 }}>
                为金蝶查询接口提供参数。使用 <Text code>{'${trigger.formData.组件ID}'}</Text> 引用宜搭触发数据，
                如 <Text code>{'${trigger.formData.serialNumberField_mn79ji9t}'}</Text>
              </Text>
              <FieldMappingList
                items={recordToList(step.field_mapping)}
                onChange={(items) => updateStep(step.id, { field_mapping: listToRecord(items) })}
                keyPlaceholder="查询参数名 (如 billno)"
                valuePlaceholder="值或引用 (如 ${trigger.formData.serialNumberField_mn79ji9t})"
              />
            </>
          )}

          <Divider orientation={'left' as any} style={{ fontSize: 13 }}>响应提取 & 高级</Divider>
          <Text type="secondary" style={{ fontSize: 12, display: 'block', marginBottom: 4 }}>
            从当前步骤的响应中提取字段供后续步骤使用。
            在后续步骤的字段映射值中可用 <Text code>{'${stepN.字段名}'}</Text> 引用，如 <Text code>{'${step1.billno}'}</Text>
          </Text>
          <FieldMappingList
            items={recordToList(step.response_mapping)}
            onChange={(items) => updateStep(step.id, { response_mapping: listToRecord(items) })}
            keyPlaceholder="输出名称 (如 billno)"
            valuePlaceholder="字段路径 (如 data.result[0].billno)"
          />
          {isKingdee && (
            <div style={{ marginTop: 12 }}>
              <Text type="secondary" style={{ fontSize: 12, display: 'block', marginBottom: 4 }}>自定义请求头</Text>
              <FieldMappingList
                items={recordToList(step.extra_headers)}
                onChange={(items) => updateStep(step.id, { extra_headers: listToRecord(items) })}
                keyPlaceholder="Header 名称"
                valuePlaceholder="Header 值"
                addButtonText="添加请求头"
              />
            </div>
          )}
          <Space style={{ display: 'flex', marginTop: 16 }} align="start">
            <Form.Item label="重试次数" style={{ marginBottom: 0 }}>
              <InputNumber min={0} max={10} value={step.retry_count} onChange={(val) => updateStep(step.id, { retry_count: val ?? 3 })} />
            </Form.Item>
            <Form.Item label="超时(秒)" style={{ marginBottom: 0 }}>
              <InputNumber min={5} max={300} value={step.timeout_seconds} onChange={(val) => updateStep(step.id, { timeout_seconds: val ?? 30 })} />
            </Form.Item>
          </Space>
          <Form.Item style={{ marginTop: 12 }}>
            <Button icon={<ExperimentOutlined />} onClick={() => handleTestSingleStep(step.step_order)}>测试此步骤</Button>
          </Form.Item>
        </Form>
      </Card>
    );
  };

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
        <div>
          <Title level={4} style={{ margin: 0 }}>步骤链配置</Title>
          {schemeName && <Text type="secondary">{schemeName}</Text>}
          <Text code style={{ fontSize: 11, marginLeft: 8 }}>
            ID: {id}
            <CopyOutlined
              style={{ marginLeft: 4, cursor: 'pointer' }}
              onClick={() => { navigator.clipboard.writeText(id!); message.success('已复制方案ID'); }}
            />
          </Text>
        </div>
        <Space>
          <Button onClick={() => navigate('/schemes')}>返回方案列表</Button>
        </Space>
      </div>

      {/* ── Scheme-level field config ── */}
      <Card title="字段映射配置" style={{ marginBottom: 16 }} loading={loading}>
        <Form layout="vertical" size="small">
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 8 }}>
            <Text type="secondary" style={{ fontSize: 12 }}>
              {formComponents.length > 0 ? `已加载 ${formComponents.length} 个宜搭表单组件` : '尚未加载宜搭组件'}
            </Text>
            <Button size="small" icon={<ReloadOutlined />} loading={syncingComponents} onClick={syncComponents}>
              同步宜搭组件
            </Button>
          </div>
          <Text type="secondary" style={{ fontSize: 12, display: 'block', marginBottom: 8, marginTop: 4 }}>
            字段映射双向生效：正向（宜搭→金蝶提交）和反向（金蝶查询→宜搭回写）共用此映射表
          </Text>

          {/* 自动展示所有字段 — 按层级分组，含明细行配置 */}
          <FieldAutoMapping
            components={formComponents}
            mapping={fieldConfig.field_mapping}
            onChange={(mapping: Record<string, string[]>) =>
              setFieldConfig((p) => ({ ...p, field_mapping: mapping }))
            }
            valuePlaceholder="金蝶字段名"
          />

          {/* 金蝶子表分组 — 用于 entry_bank / entry_linkman 等命名子表（非 billentry） */}
          <div style={{ marginTop: 16, borderTop: '1px solid #f0f0f0', paddingTop: 12 }}>
            <div style={{ fontWeight: 500, fontSize: 13, marginBottom: 4, color: '#fa8c16' }}>
              金蝶子表分组
            </div>
            <Text type="secondary" style={{ fontSize: 12, display: 'block', marginBottom: 8 }}>
              仅当金蝶 API 使用 <Text code>entry_bank</Text> / <Text code>entry_linkman</Text> 等命名子表
              （而非 <Text code>billentry</Text>）时配置。
              下方列出的金蝶字段会从主表抽出，作为单行放入对应子表数组。
            </Text>
            <SubTableGroupsEditor
              groups={fieldConfig.subtable_field_groups}
              availableFieldNames={Object.keys(fieldConfig.field_mapping || {}).filter(
                (k) => (fieldConfig.field_mapping[k] || []).length > 0
              )}
              fieldMapping={fieldConfig.field_mapping}
              onChange={(groups) =>
                setFieldConfig((p) => ({ ...p, subtable_field_groups: groups }))
              }
            />
          </div>

          <div style={{ marginTop: 16, borderTop: '1px solid #f0f0f0', paddingTop: 12 }}>
            <Button type="primary" onClick={saveFieldConfig} loading={savingConfig}>保存字段配置</Button>
          </div>
        </Form>
      </Card>

      {/* ── Steps chain ── */}
      <Card title="步骤链" loading={loading}>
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
            <JsonTreeNode data={testResult} path="" defaultExpanded={2} />
          </div>
        ) : null}
      </Modal>
    </div>
  );
}

/** Group flat components into { mainFields, subforms: { [tableFieldId]: { label, children } } } */
function groupComponents(components: FormComponent[]) {
  const tableFieldMap = new Map<string, FormComponent>();
  const mainFields: FormComponent[] = [];
  const subformChildren = new Map<string, FormComponent[]>();

  // First pass: identify TableField (subform) components
  for (const comp of components) {
    if (comp.componentName === 'TableField') {
      tableFieldMap.set(comp.fieldId, comp);
      subformChildren.set(comp.fieldId, []);
    }
  }

  // Second pass: classify by parentId
  for (const comp of components) {
    if (comp.componentName === 'TableField') continue; // already handled
    if (comp.parentId && tableFieldMap.has(comp.parentId)) {
      subformChildren.get(comp.parentId)!.push(comp);
    } else {
      mainFields.push(comp);
    }
  }

  const subforms = Array.from(tableFieldMap.entries()).map(([id, comp]) => ({
    fieldId: id,
    label: comp.label,
    children: subformChildren.get(id) || [],
  }));

  return { mainFields, subforms };
}

/** Auto-populated field mapping: shows ALL yida fields grouped by hierarchy.
 *  Each row manages its own target list in local state, avoiding cross-row
 *  coupling that caused "editing one affects others".
 */
function FieldAutoMapping({
  components,
  mapping,
  onChange,
  valuePlaceholder = '金蝶字段名',
}: {
  components: FormComponent[];
  mapping: Record<string, string[]>;
  onChange: (mapping: Record<string, string[]>) => void;
  valuePlaceholder?: string;
}) {
  const grouped = useMemo(() => groupComponents(components), [components]);

  // Per-row component that owns its target list locally.
  // Only syncs to parent mapping via rebuildFromLocal().
  const renderRow = (comp: FormComponent) => (
    <TargetRow
      key={comp.fieldId}
      comp={comp}
      mapping={mapping}
      onMappingChange={onChange}
      valuePlaceholder={valuePlaceholder}
    />
  );

  if (components.length === 0) {
    return <Text type="secondary" style={{ fontSize: 12 }}>请先点击上方「同步宜搭组件」按钮</Text>;
  }

  return (
    <div>
      {grouped.mainFields.length > 0 && (
        <div style={{ marginBottom: 16 }}>
          <div style={{ fontWeight: 500, fontSize: 13, marginBottom: 6, color: '#1677ff' }}>
            主表字段 ({grouped.mainFields.length})
          </div>
          {grouped.mainFields.map(renderRow)}
        </div>
      )}

      {grouped.subforms.map((sub) => (
        <div key={sub.fieldId} style={{ marginBottom: 16, padding: '8px 0' }}>
          <div style={{ fontWeight: 500, fontSize: 13, marginBottom: 6, color: '#722ed1' }}>
            明细表: {sub.label}
          </div>
          <div style={{ display: 'flex', alignItems: 'flex-start', marginBottom: 12, gap: 8, flexDirection: 'column' }}>
            <div style={{ display: 'flex', alignItems: 'center', width: '100%', gap: 8 }}>
              <span style={{ width: 180, flexShrink: 0, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }} title={sub.label}>{sub.label}</span>
              <Tag color="purple" style={{ flexShrink: 0, width: 56, textAlign: 'center' }}>明细表</Tag>
            </div>
            <div style={{ marginLeft: 244, width: 'calc(100% - 244px)' }}>
              <Text type="secondary" style={{ fontSize: 12 }}>明细表字段请在子字段中配置</Text>
            </div>
          </div>
          {sub.children.map(renderRow)}
        </div>
      ))}
    </div>
  );
}


/** Single YiDa component row with its own local target list.
 *  Editing this row only rebuilds the global mapping for THIS component's field.
 */
function TargetRow({
  comp,
  mapping,
  onMappingChange,
  valuePlaceholder = '金蝶字段名',
}: {
  comp: FormComponent;
  mapping: Record<string, string[]>;
  onMappingChange: (mapping: Record<string, string[]>) => void;
  valuePlaceholder?: string;
}) {
  // Derive this component's targets from mapping, stored in local state.
  const getTargetsFromMapping = () => {
    const targets: string[] = [];
    for (const [kf, yids] of Object.entries(mapping || {})) {
      const yidList = Array.isArray(yids) ? yids : (yids ? [yids as unknown as string] : []);
      for (const yid of yidList) {
        if (yid === comp.fieldId) targets.push(kf);
      }
    }
    return targets;
  };

  const [targets, setTargets] = useState<string[]>(getTargetsFromMapping);

  // Sync from mapping prop when it changes externally (e.g. save/load)
  const [lastMappingRef, setLastMappingRef] = useState(mapping);
  if (mapping !== lastMappingRef) {
    setTargets(getTargetsFromMapping());
    setLastMappingRef(mapping);
  }

  // Rebuild global mapping: remove this component from all entries,
  // then add back with the new target list.
  const syncToParent = (newTargets: string[]) => {
    const next: Record<string, string[]> = {};
    for (const [kf, yids] of Object.entries(mapping || {})) {
      const filtered = yids.filter(y => y !== comp.fieldId);
      if (filtered.length > 0) next[kf] = filtered;
    }
    for (const kf of newTargets) {
      const trimmed = kf.trim();
      if (!trimmed) continue; // skip empty targets on sync
      if (!next[trimmed]) next[trimmed] = [];
      if (!next[trimmed].includes(comp.fieldId)) {
        next[trimmed].push(comp.fieldId);
      }
    }
    onMappingChange(next);
  };

  const handleAdd = () => {
    setTargets(prev => [...prev, '']);
  };

  const handleRemove = (idx: number) => {
    const next = targets.filter((_, i) => i !== idx);
    setTargets(next);
    syncToParent(next);
  };

  const handleChange = (idx: number, value: string) => {
    const next = targets.map((t, i) => (i === idx ? value : t));
    setTargets(next);
    // Only sync to parent if the value is non-empty (avoid polluting mapping)
    if (value.trim()) {
      syncToParent(next);
    }
  };

  const handleBlur = () => {
    // On blur, sync everything (cleanup empty entries)
    syncToParent(targets);
  };

  return (
    <div style={{ display: 'flex', alignItems: 'flex-start', marginBottom: 12, gap: 8, flexDirection: 'column' }}>
      <div style={{ display: 'flex', alignItems: 'center', width: '100%', gap: 8 }}>
        <span style={{ width: 180, flexShrink: 0, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }} title={comp.label}>{comp.label}</span>
        <Tag style={{ flexShrink: 0, width: 56, textAlign: 'center' }}>{COMPONENT_TYPE_ZH[comp.componentName] || comp.componentName}</Tag>
        {targets.filter(t => t.trim()).length > 0 && <Tag color="blue">{targets.filter(t => t.trim()).length} 个目标</Tag>}
      </div>
      <div style={{ marginLeft: 244, width: 'calc(100% - 244px)', display: 'flex', flexDirection: 'column', gap: 4 }}>
        {targets.length === 0 ? (
          <Text type="secondary" style={{ fontSize: 12 }}>尚未配置目标字段</Text>
        ) : (
          targets.map((kf, targetIdx) => (
            <Space key={targetIdx} style={{ display: 'flex' }} align="baseline">
              <Input
                value={kf}
                onChange={(e) => handleChange(targetIdx, e.target.value)}
                onBlur={handleBlur}
                placeholder={`${valuePlaceholder} #${targetIdx + 1}`}
                style={{ width: 240 }}
                allowClear
              />
              <Button
                type="text"
                size="small"
                icon={<DeleteOutlined />}
                onClick={() => handleRemove(targetIdx)}
                aria-label={`删除目标 #${targetIdx + 1}`}
              />
            </Space>
          ))
        )}
        <Button
          type="dashed"
          size="small"
          icon={<PlusOutlined />}
          onClick={handleAdd}
          style={{ width: 180 }}
        >
          添加目标字段
        </Button>
      </div>
    </div>
  );
}

/** Reusable key-value pair editor for field mapping lists */
function FieldMappingList({
  items: propItems,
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
  // Use local state so empty rows (newly added, not yet filled) persist in the UI.
  // The parent stores a Record<string, string> and listToRecord() filters incomplete
  // entries — that's fine for persistence, but the UI needs to keep showing the row
  // until the user fills in both key and value.
  const [items, setItems] = useState(propItems);
  const [jsonModalOpen, setJsonModalOpen] = useState(false);
  const [jsonText, setJsonText] = useState('');

  const addItem = () => {
    const newItems = [...items, { key: '', value: '' }];
    setItems(newItems);
  };

  const removeItem = (index: number) => {
    const updated = items.filter((_, i) => i !== index);
    setItems(updated);
    onChange(updated);
  };

  const updateItem = (index: number, field: 'key' | 'value', val: string) => {
    const updated = items.map((item, i) =>
      i === index ? { ...item, [field]: val } : item
    );
    setItems(updated);
    onChange(updated);
  };

  const handleJsonImport = () => {
    try {
      const parsed = JSON.parse(jsonText);
      if (typeof parsed !== 'object' || parsed === null || Array.isArray(parsed)) {
        message.error('请输入一个 JSON 对象，如 {"key": "value"}');
        return;
      }
      const entries = Object.entries(parsed).map(([k, v]) => ({
        key: k,
        value: typeof v === 'string' ? v : JSON.stringify(v),
      }));
      const merged = [...items, ...entries];
      setItems(merged);
      onChange(merged);
      setJsonModalOpen(false);
      setJsonText('');
      message.success(`成功导入 ${entries.length} 条映射`);
    } catch {
      message.error('JSON 格式错误，请检查后重试');
    }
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
        <Space>
          <Button
            type="dashed"
            onClick={addItem}
            icon={<PlusOutlined />}
            size="small"
          >
            {addButtonText || (keyLabel ? '添加响应字段' : '添加映射')}
          </Button>
          <Button
            type="dashed"
            onClick={() => setJsonModalOpen(true)}
            icon={<ImportOutlined />}
            size="small"
          >
            从 JSON 导入
          </Button>
        </Space>
      </Form.Item>
      <Modal
        title="从 JSON 导入映射"
        open={jsonModalOpen}
        onOk={handleJsonImport}
        onCancel={() => { setJsonModalOpen(false); setJsonText(''); }}
        okText="导入"
        cancelText="取消"
        width={520}
      >
        <Typography.Paragraph type="secondary" style={{ fontSize: 12, marginBottom: 8 }}>
          粘贴一个 JSON 对象，键值将自动填充为映射条目。已有的条目不会被覆盖。
        </Typography.Paragraph>
        <Input.TextArea
          value={jsonText}
          onChange={(e) => setJsonText(e.target.value)}
          placeholder={'{\n  "field1": "value1",\n  "field2": "value2"\n}'}
          rows={10}
          style={{ fontFamily: 'monospace' }}
        />
      </Modal>
    </div>
  );
}

// ---------------------------------------------------------------------------
// JsonTreeNode: Interactive JSON tree with click-to-copy paths
// ---------------------------------------------------------------------------

function JsonTreeNode({
  data,
  path,
  defaultExpanded = 0,
  depth = 0,
}: {
  data: unknown;
  path: string;
  defaultExpanded?: number;
  depth?: number;
}) {
  const [expanded, setExpanded] = useState(depth < defaultExpanded);

  if (data === null || data === undefined) {
    return <LeafNode path={path} value="null" type="null" />;
  }

  if (typeof data !== 'object') {
    const type = typeof data === 'number' ? 'number' : typeof data === 'boolean' ? 'boolean' : 'string';
    return <LeafNode path={path} value={String(data)} type={type} />;
  }

  if (Array.isArray(data)) {
    if (data.length === 0) {
      return <LeafNode path={path} value="[]" type="array" />;
    }
    return (
      <div style={{ marginLeft: depth > 0 ? 16 : 0 }}>
        <div
          style={{ cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 4, marginBottom: 2 }}
          onClick={() => setExpanded(!expanded)}
        >
          {expanded ? <DownOutlined style={{ fontSize: 10 }} /> : <RightOutlined style={{ fontSize: 10 }} />}
          <Text strong style={{ fontSize: 12 }}>{path || 'root'}</Text>
          <Tag color="blue" style={{ fontSize: 10, lineHeight: '16px', margin: 0 }}>
            Array[{data.length}]
          </Tag>
          <CopyPathButton path={path} />
        </div>
        {expanded && data.map((item, idx) => (
          <JsonTreeNode
            key={idx}
            data={item}
            path={path ? `${path}.${idx}` : `${idx}`}
            defaultExpanded={defaultExpanded}
            depth={depth + 1}
          />
        ))}
      </div>
    );
  }

  // Object
  const entries = Object.entries(data as Record<string, unknown>);
  if (entries.length === 0) {
    return <LeafNode path={path} value="{}" type="object" />;
  }
  return (
    <div style={{ marginLeft: depth > 0 ? 16 : 0 }}>
      <div
        style={{ cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 4, marginBottom: 2 }}
        onClick={() => setExpanded(!expanded)}
      >
        {expanded ? <DownOutlined style={{ fontSize: 10 }} /> : <RightOutlined style={{ fontSize: 10 }} />}
        <Text strong style={{ fontSize: 12 }}>{path || 'root'}</Text>
        <Tag color="green" style={{ fontSize: 10, lineHeight: '16px', margin: 0 }}>
          Object{`{${entries.length}}`}
        </Tag>
        <CopyPathButton path={path} />
      </div>
      {expanded && entries.map(([key, value]) => (
        <JsonTreeNode
          key={key}
          data={value}
          path={path ? `${path}.${key}` : key}
          defaultExpanded={defaultExpanded}
          depth={depth + 1}
        />
      ))}
    </div>
  );
}

function LeafNode({ path, value, type }: { path: string; value: string; type: string }) {
  const colorMap: Record<string, string> = {
    string: '#52c41a',
    number: '#1677ff',
    boolean: '#fa8c16',
    null: '#999',
    array: '#999',
    object: '#999',
  };
  return (
    <div
      style={{
        marginLeft: 16,
        display: 'flex',
        alignItems: 'center',
        gap: 6,
        marginBottom: 2,
        padding: '1px 4px',
        borderRadius: 3,
        cursor: 'pointer',
      }}
      onClick={() => {
        navigator.clipboard.writeText(path);
        message.success({ content: `已复制路径: ${path}`, duration: 2 });
      }}
      onMouseEnter={(e) => { (e.currentTarget as HTMLElement).style.background = '#e6f4ff'; }}
      onMouseLeave={(e) => { (e.currentTarget as HTMLElement).style.background = 'transparent'; }}
    >
      <Text code style={{ fontSize: 11, color: '#333' }}>{path.split('.').pop()}</Text>
      <Text style={{ fontSize: 11, color: colorMap[type] || '#999', fontFamily: 'monospace' }}>
        {value.length > 60 ? value.slice(0, 60) + '...' : value}
      </Text>
      <Tooltip title={`点击复制路径: ${path}`}>
        <SnippetsOutlined style={{ fontSize: 10, color: '#999' }} />
      </Tooltip>
    </div>
  );
}

function CopyPathButton({ path }: { path: string }) {
  if (!path) return null;
  return (
    <Tooltip title={`复制路径: ${path}`}>
      <SnippetsOutlined
        style={{ fontSize: 10, color: '#999', cursor: 'pointer' }}
        onClick={(e) => {
          e.stopPropagation();
          navigator.clipboard.writeText(path);
          message.success({ content: `已复制路径: ${path}`, duration: 2 });
        }}
      />
    </Tooltip>
  );
}

// ---------------------------------------------------------------------------
// SubTableGroupsEditor: structured editor for subtable_field_groups
// Supports two formats:
//   List:  {subtable_name: [kingdee_field_names]}  — for regular sub-tables
//   Dict:  {subtable_name: {kd_field: attachment_prop}} — for attachment expansion
// Auto-detects attachment fields and shows property mapping UI.
// ---------------------------------------------------------------------------

// Attachment properties available for mapping
const ATTACHMENT_PROPERTIES = [
  { value: 'downloadUrl', label: '下载地址 (downloadUrl)' },
  { value: 'name', label: '文件名 (name)' },
  { value: 'previewUrl', label: '预览地址 (previewUrl)' },
  { value: 'size', label: '文件大小 (size)' },
  { value: 'fileUuid', label: '文件ID (fileUuid)' },
  { value: 'url', label: 'URL (url)' },
  { value: '__count__', label: '附件数量 (__count__)' },
] as const;

function isAttachmentMapping(
  groupName: string,
  fieldMapping: Record<string, string[]>,
): boolean {
  const sources = fieldMapping?.[groupName];
  if (!Array.isArray(sources)) return false;
  return sources.some(
    (s) =>
      typeof s === 'string' &&
      (s.startsWith('attachmentField_') || s.startsWith('imageField_')),
  );
}

function SubTableGroupsEditor({
  groups,
  availableFieldNames,
  fieldMapping,
  onChange,
}: {
  groups: Record<string, string[] | Record<string, string>>;
  availableFieldNames: string[];
  fieldMapping: Record<string, string[]>;
  onChange: (groups: Record<string, string[] | Record<string, string>>) => void;
}) {
  const entries = Object.entries(groups || {});

  const handleAdd = () => {
    onChange({ ...groups, ['entry_new_' + (entries.length + 1)]: [] });
  };

  const handleRename = (oldName: string, newName: string) => {
    if (!newName.trim() || newName === oldName) return;
    const next: Record<string, string[] | Record<string, string>> = {};
    for (const [k, v] of Object.entries(groups)) {
      next[k === oldName ? newName : k] = v;
    }
    onChange(next);
  };

  const handleRemove = (name: string) => {
    const next = { ...groups };
    delete next[name];
    onChange(next);
  };

  if (entries.length === 0) {
    return (
      <div>
        <Text type="secondary" style={{ fontSize: 12, display: 'block', marginBottom: 8 }}>
          暂未配置子表分组。采购订单等使用 billentry 的 API 无需配置。
        </Text>
        <Button
          type="dashed"
          size="small"
          icon={<PlusOutlined />}
          onClick={handleAdd}
        >
          添加子表分组
        </Button>
      </div>
    );
  }

  return (
    <div>
      {entries.map(([name, fields]) => {
        const isAttachment = isAttachmentMapping(name, fieldMapping);
        return (
          <Card
            key={name}
            size="small"
            style={{
              marginBottom: 8,
              background: isAttachment ? '#f6ffed' : '#fffbe6',
              borderColor: isAttachment ? '#b7eb8f' : '#ffe58f',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 8 }}>
              <Tag color={isAttachment ? 'green' : 'orange'} style={{ flexShrink: 0 }}>
                {isAttachment ? '附件子表' : '子表'}
              </Tag>
              <Input
                defaultValue={name}
                onBlur={(e) => handleRename(name, e.target.value.trim())}
                placeholder="子表名 (如 entry_bank)"
                style={{ width: 220 }}
              />
              <div style={{ flex: 1 }} />
              <Popconfirm
                title={`确定删除子表「${name}」？`}
                onConfirm={() => handleRemove(name)}
                okText="确定"
                cancelText="取消"
              >
                <Button type="text" size="small" danger icon={<DeleteOutlined />} />
              </Popconfirm>
            </div>

            {isAttachment ? (
              /* Attachment property mapping: dict format */
              <AttachmentMappingEditor
                mappings={
                  (fields && typeof fields === 'object' && !Array.isArray(fields))
                    ? fields as Record<string, string>
                    : {}
                }
                onChange={(mappings) => onChange({ ...groups, [name]: mappings })}
              />
            ) : (
              /* Regular field selection: list format */
              <div>
                <Text type="secondary" style={{ fontSize: 12, display: 'block', marginBottom: 4 }}>
                  包含的金蝶字段（从上方字段映射中选择）
                </Text>
                <Select
                  mode="multiple"
                  value={Array.isArray(fields) ? fields : []}
                  onChange={(vals) => onChange({ ...groups, [name]: vals })}
                  placeholder="选择要放入此子表的字段"
                  style={{ width: '100%' }}
                  options={availableFieldNames.map((n) => ({ value: n, label: n }))}
                  allowClear
                  maxTagCount="responsive"
                />
              </div>
            )}
          </Card>
        );
      })}
      <Button
        type="dashed"
        size="small"
        icon={<PlusOutlined />}
        onClick={handleAdd}
        style={{ marginTop: 4 }}
      >
        添加子表分组
      </Button>
    </div>
  );
}

// ---------------------------------------------------------------------------
// AttachmentMappingEditor: key-value editor for attachment → Kingdee field mapping
// Each row: {金蝶字段名} ← {附件属性}
// ---------------------------------------------------------------------------

function AttachmentMappingEditor({
  mappings,
  onChange,
}: {
  mappings: Record<string, string>;
  onChange: (mappings: Record<string, string>) => void;
}) {
  const entries = Object.entries(mappings || {});
  const [showSample, setShowSample] = useState(false);

  const handleAdd = () => {
    onChange({ ...mappings, ['field_' + (entries.length + 1)]: 'downloadUrl' });
  };

  const handleUpdate = (kdField: string, prop: string, newKdField?: string, newProp?: string) => {
    const next: Record<string, string> = {};
    for (const [k, v] of entries) {
      if (k === kdField && v === prop) {
        next[newKdField || k] = newProp || v;
      } else {
        next[k] = v;
      }
    }
    onChange(next);
  };

  const handleRemove = (kdField: string, prop: string) => {
    const next: Record<string, string> = {};
    for (const [k, v] of entries) {
      if (k !== kdField || v !== prop) {
        next[k] = v;
      }
    }
    onChange(next);
  };

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', marginBottom: 4 }}>
        <Text type="secondary" style={{ fontSize: 12 }}>
          配置金蝶字段 ← 附件属性映射
        </Text>
        <Button
          type="link"
          size="small"
          onClick={() => setShowSample(!showSample)}
          style={{ padding: 0, marginLeft: 8, fontSize: 12 }}
        >
          {showSample ? '收起示例' : '查看附件数据示例'}
        </Button>
      </div>

      {showSample && (
        <Card
          size="small"
          style={{
            marginBottom: 8,
            background: '#f5f5f5',
            fontSize: 12,
            fontFamily: 'monospace',
          }}
        >
          <Text strong style={{ fontSize: 12 }}>宜搭附件字段返回的数据格式：</Text>
          <pre style={{ margin: '4px 0 0', fontSize: 11, color: '#666', whiteSpace: 'pre-wrap' }}>
{`[{
  "downloadUrl": "https://xxx.aliwork.com/ossFileHandle?...&type=download",
  "name": "供应商新建流程.jpg",
  "previewUrl": "https://xxx.aliwork.com/ossFileHandle?...&type=open",
  "size": 285300,
  "fileUuid": "APP_XXX_FILE_UUID",
  "url": "https://xxx.aliwork.com/ossFileHandle?...&type=download"
}]`}
          </pre>
          <Text type="secondary" style={{ fontSize: 11, display: 'block', marginTop: 4 }}>
            可选属性：downloadUrl（下载地址）、name（文件名）、previewUrl（预览地址）、size（文件大小）、fileUuid（文件ID）、url（地址）、__count__（附件数量）
          </Text>
        </Card>
      )}

      {entries.map(([kdField, prop]) => (
        <div key={kdField + '_' + prop} style={{ display: 'flex', gap: 4, marginBottom: 4 }}>
          <Input
            value={kdField}
            onChange={(e) => handleUpdate(kdField, prop, e.target.value, undefined)}
            placeholder="金蝶字段名"
            style={{ flex: 1 }}
          />
          <Text style={{ lineHeight: '32px', color: '#999' }}>←</Text>
          <Select
            value={prop}
            onChange={(val) => handleUpdate(kdField, prop, undefined, val)}
            style={{ flex: 1 }}
            options={ATTACHMENT_PROPERTIES.map((p) => ({ value: p.value, label: p.label }))}
          />
          <Button
            type="text"
            size="small"
            danger
            icon={<DeleteOutlined />}
            onClick={() => handleRemove(kdField, prop)}
            style={{ flexShrink: 0 }}
          />
        </div>
      ))}
      <Button type="dashed" size="small" icon={<PlusOutlined />} onClick={handleAdd}>
        添加映射
      </Button>
    </div>
  );
}
