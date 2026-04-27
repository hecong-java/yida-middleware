import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  Card,
  Form,
  Input,
  Button,
  Space,
  Divider,
  Typography,
  message,
  Empty,
  Collapse,
  Tag,
  Badge,
  Tooltip,
  AutoComplete,
} from 'antd';
import {
  FontSizeOutlined,
  AlignLeftOutlined,
  CalculatorOutlined,
  CheckCircleOutlined,
  CheckSquareOutlined,
  StarOutlined,
  DownCircleOutlined,
  AppstoreOutlined,
  ApartmentOutlined,
  CalendarOutlined,
  PictureOutlined,
  PaperClipOutlined,
  UserOutlined,
  TeamOutlined,
  TableOutlined,
  GlobalOutlined,
  EnvironmentOutlined,
  EditOutlined,
  LinkOutlined,
  QuestionCircleOutlined,
  SyncOutlined,
} from '@ant-design/icons';
import { schemesApi, kingdeeApi } from '../../services/api';

const { Title, Text } = Typography;

// --- Type definitions ---

interface FormComponent {
  componentId: string;
  label: string;
  componentType: string;
  required: boolean;
  children?: FormComponent[];
  _removed?: boolean;
}

interface KingdeeFieldCatalogItem {
  field_name: string;
  label: string;
  category: 'header' | 'entry';
  field_type: string;
  is_required: boolean;
  is_constant: boolean;
  default_value: string;
  description: string;
}

// --- Type icon mapping (22 types + unknown fallback) ---

const TYPE_ICON_MAP: Record<string, { icon: React.ReactNode; color: string }> = {
  textField: { icon: <FontSizeOutlined />, color: '#1677ff' },
  textareaField: { icon: <AlignLeftOutlined />, color: '#1677ff' },
  numberField: { icon: <CalculatorOutlined />, color: '#52c41a' },
  radioField: { icon: <CheckCircleOutlined />, color: '#722ed1' },
  checkboxField: { icon: <CheckSquareOutlined />, color: '#722ed1' },
  rateField: { icon: <StarOutlined />, color: '#faad14' },
  selectField: { icon: <DownCircleOutlined />, color: '#13c2c2' },
  multiSelectField: { icon: <AppstoreOutlined />, color: '#13c2c2' },
  cascaderField: { icon: <ApartmentOutlined />, color: '#13c2c2' },
  dateField: { icon: <CalendarOutlined />, color: '#eb2f96' },
  dateRangeField: { icon: <CalendarOutlined />, color: '#eb2f96' },
  imageField: { icon: <PictureOutlined />, color: '#fa541c' },
  attachmentField: { icon: <PaperClipOutlined />, color: '#fa541c' },
  employeeField: { icon: <UserOutlined />, color: '#2f54eb' },
  departmentField: { icon: <TeamOutlined />, color: '#2f54eb' },
  tableField: { icon: <TableOutlined />, color: '#1677ff' },
  countryRegionField: { icon: <GlobalOutlined />, color: '#13c2c2' },
  addressField: { icon: <EnvironmentOutlined />, color: '#13c2c2' },
  citySelectField: { icon: <EnvironmentOutlined />, color: '#13c2c2' },
  richTextField: { icon: <EditOutlined />, color: '#1677ff' },
  hyperlinkField: { icon: <LinkOutlined />, color: '#1677ff' },
  associationField: { icon: <LinkOutlined />, color: '#722ed1' },
};

const UNKNOWN_ICON = { icon: <QuestionCircleOutlined />, color: '#999' };

function getTypeIcon(componentType: string) {
  return TYPE_ICON_MAP[componentType] || UNKNOWN_ICON;
}

// --- Mapping reverse lookup ---

/** Build reverse lookup: {yida_component_id -> kingdee_field_name} */
function yidaToKingdee(mapping: Record<string, string>): Record<string, string> {
  const reverse: Record<string, string> = {};
  for (const [kdField, yidaId] of Object.entries(mapping)) {
    reverse[yidaId] = kdField;
  }
  return reverse;
}

// --- Main component ---

export default function MappingsPage() {
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [pageLoading, setPageLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();

  // YiDa fields from component sync
  const [formComponents, setFormComponents] = useState<FormComponent[]>([]);
  const [syncedAt, setSyncedAt] = useState<string>('');

  // Kingdee field catalog for AutoComplete
  const [kingdeeFields, setKingdeeFields] = useState<KingdeeFieldCatalogItem[]>([]);

  // Current mapping state: {kingdee_field: yida_component_id}
  const [headerMapping, setHeaderMapping] = useState<Record<string, string>>({});
  const [entryMapping, setEntryMapping] = useState<Record<string, string>>({});

  // AutoComplete values: {yida_component_id: kingdee_field_name}
  const [headerAutoValues, setHeaderAutoValues] = useState<Record<string, string>>({});
  const [entryAutoValues, setEntryAutoValues] = useState<Record<string, string>>({});

  useEffect(() => {
    if (id) {
      Promise.all([fetchMappings(id), fetchKingdeeFields(), fetchSchemeData(id)])
        .finally(() => setPageLoading(false));
    }
  }, [id]);

  const fetchMappings = async (schemeId: string) => {
    try {
      const res = await schemesApi.getMappings(schemeId);
      const data = res.data;
      form.setFieldsValue({
        subform_component_id: data.subform_component_id || '',
        entry_id_yida_field: data.entry_id_yida_field || '',
      });
      const hm = data.header_mapping || {};
      const em = data.entry_mapping || {};
      setHeaderMapping(hm);
      setEntryMapping(em);
      setHeaderAutoValues(yidaToKingdee(hm));
      setEntryAutoValues(yidaToKingdee(em));
    } catch {
      message.error('操作失败，请稍后重试');
    }
  };

  const fetchKingdeeFields = async () => {
    try {
      const res = await kingdeeApi.getFields();
      setKingdeeFields(res.data || []);
    } catch {
      // Non-blocking: catalog is optional reference
    }
  };

  const fetchSchemeData = async (schemeId: string) => {
    try {
      const res = await schemesApi.get(schemeId);
      const data = res.data;
      if (data.form_components?.components) {
        setFormComponents(data.form_components.components);
        if (data.form_components.synced_at) {
          setSyncedAt(data.form_components.synced_at);
        }
      }
    } catch {
      // Scheme data fetch is non-blocking for component display
    }
  };

  const handleSync = async () => {
    if (!id) return;
    setSyncing(true);
    try {
      const res = await schemesApi.syncComponents(id);
      const data = res.data;
      const components: FormComponent[] = data.form_components?.components || [];
      setFormComponents(components);
      setSyncedAt(data.form_components?.synced_at || new Date().toISOString());
      message.success(`字段同步成功，共 ${data.component_count ?? components.length} 个字段`);
    } catch (err: any) {
      const errMsg = err.response?.data?.detail || err.message || '未知错误';
      message.error(`字段同步失败：${errMsg}。请检查宜搭表单配置后重试。`);
    } finally {
      setSyncing(false);
    }
  };

  // Build AutoComplete options from kingdee field catalog
  const buildAutoOptions = (category: 'header' | 'entry') => {
    const filtered = kingdeeFields.filter((f) => f.category === category);
    return filtered.map((f) => ({
      value: f.field_name,
      label: `${f.label}: ${f.field_name}`,
    }));
  };

  // Save all mappings
  const handleSave = async () => {
    if (!id) return;
    setLoading(true);
    try {
      const subformComponentId = form.getFieldValue('subform_component_id') || '';
      const entryIdYidaField = form.getFieldValue('entry_id_yida_field') || '';

      // Rebuild mapping dicts from AutoComplete values
      const newHeaderMapping: Record<string, string> = {};
      for (const [yidaId, kdField] of Object.entries(headerAutoValues)) {
        if (kdField) {
          newHeaderMapping[kdField] = yidaId;
        }
      }

      const newEntryMapping: Record<string, string> = {};
      for (const [yidaId, kdField] of Object.entries(entryAutoValues)) {
        if (kdField) {
          newEntryMapping[kdField] = yidaId;
        }
      }

      await schemesApi.updateMappings(id, {
        subform_component_id: subformComponentId,
        entry_id_yida_field: entryIdYidaField,
        header_mapping: newHeaderMapping,
        entry_mapping: newEntryMapping,
      });
      setHeaderMapping(newHeaderMapping);
      setEntryMapping(newEntryMapping);
      message.success('保存成功');
    } catch {
      message.error('操作失败，请稍后重试');
    } finally {
      setLoading(false);
    }
  };

  // Check if a yida component has a mapping
  const isHeaderMapped = (componentId: string) => !!headerAutoValues[componentId];
  const isEntryMapped = (componentId: string) => !!entryAutoValues[componentId];

  // Separate main form fields and subform fields
  const mainFields = formComponents.filter((c) => c.componentType !== 'tableField');
  const subformFields = formComponents.filter((c) => c.componentType === 'tableField');

  // Render a single field row: left column (yida field) + right column (kingdee auto-complete)
  const renderFieldRow = (
    comp: FormComponent,
    category: 'header' | 'entry',
    autoValues: Record<string, string>,
    setAutoValues: (v: Record<string, string>) => void,
    isMapped: (id: string) => boolean,
  ) => {
    const iconInfo = getTypeIcon(comp.componentType);
    return (
      <div
        key={comp.componentId}
        style={{
          display: 'flex',
          alignItems: 'center',
          padding: '8px 0',
          borderBottom: '1px solid #f0f0f0',
        }}
      >
        {/* Left: YiDa field info (60%) */}
        <div style={{ flex: '0 0 60%', display: 'flex', alignItems: 'center', gap: 8 }}>
          <Badge dot={isMapped(comp.componentId)} offset={[-4, 4]} color="blue">
            <span style={{ color: iconInfo.color, fontSize: 16 }}>{iconInfo.icon}</span>
          </Badge>
          <span style={{ fontWeight: 500 }}>{comp.label}</span>
          <Tooltip title={comp.componentId}>
            <Text type="secondary" style={{ fontFamily: 'monospace', fontSize: 12 }}>
              {comp.componentId}
            </Text>
          </Tooltip>
          {comp._removed && <Tag color="warning">已移除</Tag>}
        </div>
        {/* Right: Kingdee field AutoComplete (40%) */}
        <div style={{ flex: '0 0 40%', paddingLeft: 8 }}>
          <AutoComplete
            value={autoValues[comp.componentId] || ''}
            options={buildAutoOptions(category)}
            placeholder="金蝶字段名"
            style={{ width: '100%' }}
            allowClear
            filterOption={(input, option) =>
              (option?.label as string)?.toLowerCase().includes(input.toLowerCase()) ||
              (option?.value as string)?.toLowerCase().includes(input.toLowerCase())
            }
            onChange={(value) => {
              setAutoValues({ ...autoValues, [comp.componentId]: value });
            }}
          />
        </div>
      </div>
    );
  };

  return (
    <div style={{ maxWidth: 1000, margin: '0 auto' }}>
      <Card loading={pageLoading}>
        <Title level={4}>字段映射配置</Title>

        {/* Sync button bar */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
          <Button
            type="primary"
            icon={<SyncOutlined spin={syncing} />}
            onClick={handleSync}
            loading={syncing}
          >
            {syncing ? '正在同步字段...' : '同步字段'}
          </Button>
          {syncedAt && (
            <Text type="secondary" style={{ fontSize: 12 }}>
              上次同步：{new Date(syncedAt).toLocaleString('zh-CN')}
            </Text>
          )}
        </div>

        {/* Empty state: no components synced */}
        {formComponents.length === 0 && !syncing && (
          <Empty
            description={
              <>
                <p style={{ color: '#999', marginBottom: 4, fontSize: 14 }}>尚未同步字段</p>
                <p style={{ color: '#999', fontSize: 12 }}>
                  点击「同步字段」按钮从宜搭表单获取组件定义，然后配置字段映射关系。
                </p>
              </>
            }
          />
        )}

        {/* Two-column mapping area */}
        {formComponents.length > 0 && (
          <>
            {/* Column headers */}
            <div
              style={{
                display: 'flex',
                padding: '8px 0',
                borderBottom: '2px solid #d9d9d9',
                marginBottom: 4,
                fontWeight: 600,
                fontSize: 13,
                color: '#666',
              }}
            >
              <div style={{ flex: '0 0 60%' }}>宜搭字段</div>
              <div style={{ flex: '0 0 40%', paddingLeft: 8 }}>金蝶字段</div>
            </div>

            {/* Main form fields */}
            {mainFields.length > 0 && (
              <>
                <Divider orientation="left" style={{ fontSize: 13, margin: '12px 0 4px' }}>
                  主表字段
                </Divider>
                {mainFields.map((comp) =>
                  renderFieldRow(comp, 'header', headerAutoValues, setHeaderAutoValues, isHeaderMapped),
                )}
              </>
            )}

            {/* Subform fields (collapsible) */}
            {subformFields.length > 0 && (
              <Collapse
                style={{ marginTop: 16 }}
                items={subformFields.map((sub) => ({
                  key: sub.componentId,
                  label: (
                    <span>
                      {sub.label}
                      <Tag color="blue" style={{ marginLeft: 8 }}>
                        {sub.children?.length ?? 0} 个子字段
                      </Tag>
                    </span>
                  ),
                  children: sub.children?.map((child) =>
                    renderFieldRow(
                      child,
                      'entry',
                      entryAutoValues,
                      setEntryAutoValues,
                      isEntryMapped,
                    ),
                  ),
                }))}
              />
            )}
          </>
        )}

        {/* Subform config section */}
        <Divider orientation="horizontal" style={{ marginTop: 24 }}>
          子表单配置
        </Divider>
        <Form form={form} layout="vertical">
          <Form.Item name="subform_component_id" label="子表单组件 ID">
            <Input placeholder="宜搭子表单组件标识" />
          </Form.Item>
          <Form.Item name="entry_id_yida_field" label="明细行 ID 字段">
            <Input placeholder="用于关联明细行的宜搭字段名" />
          </Form.Item>
        </Form>

        {/* Action bar */}
        <div style={{ marginTop: 24 }}>
          <Space>
            <Button type="primary" loading={loading} onClick={handleSave}>
              保存映射
            </Button>
            <Button onClick={() => navigate('/admin/schemes')}>返回方案列表</Button>
          </Space>
        </div>
      </Card>
    </div>
  );
}
