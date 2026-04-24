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
} from 'antd';
import { MinusCircleOutlined, PlusOutlined } from '@ant-design/icons';
import { schemesApi } from '../../services/api';

const { Title } = Typography;

interface MappingField {
  yida_component_id: string;
  kingdee_field_name: string;
}

interface MappingData {
  subform_component_id?: string;
  entry_id_yida_field?: string;
  header_mappings?: MappingField[];
  entry_mappings?: MappingField[];
}

export default function MappingsPage() {
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [pageLoading, setPageLoading] = useState(true);
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();

  useEffect(() => {
    if (id) fetchMappings(id);
  }, [id]);

  const fetchMappings = async (schemeId: string) => {
    setPageLoading(true);
    try {
      const res = await schemesApi.getMappings(schemeId);
      const data = res.data;
      form.setFieldsValue({
        subform_component_id: data.subform_component_id || '',
        entry_id_yida_field: data.entry_id_yida_field || '',
        header_mappings: data.header_mappings || [],
        entry_mappings: data.entry_mappings || [],
      });
    } catch {
      message.error('操作失败，请稍后重试');
    } finally {
      setPageLoading(false);
    }
  };

  const onFinish = async (values: MappingData) => {
    setLoading(true);
    try {
      await schemesApi.updateMappings(id!, values as Record<string, unknown>);
      message.success('保存成功');
    } catch {
      message.error('操作失败，请稍后重试');
    } finally {
      setLoading(false);
    }
  };

  const mappingRow = (restField: any, name: number, remove: (n: number) => void) => (
    <Space
      key={restField.key}
      style={{ display: 'flex', marginBottom: 8 }}
      align="baseline"
    >
      <Form.Item
        {...restField}
        name={[name, 'yida_component_id']}
        rules={[{ required: true, message: '请输入宜搭组件ID' }]}
      >
        <Input placeholder="宜搭组件 ID" style={{ width: 240 }} />
      </Form.Item>
      <Form.Item
        {...restField}
        name={[name, 'kingdee_field_name']}
        rules={[{ required: true, message: '请输入金蝶字段名' }]}
      >
        <Input placeholder="金蝶字段名" style={{ width: 240 }} />
      </Form.Item>
      <MinusCircleOutlined onClick={() => remove(name)} />
    </Space>
  );

  return (
    <div style={{ maxWidth: 800, margin: '0 auto' }}>
      <Card loading={pageLoading}>
        <Title level={4}>字段映射配置</Title>
        <Form form={form} layout="vertical" onFinish={onFinish}>
          {/* Subform Config */}
          <Divider orientation="horizontal">子表单配置</Divider>
          <Form.Item name="subform_component_id" label="子表单组件 ID">
            <Input placeholder="宜搭子表单组件标识" />
          </Form.Item>
          <Form.Item name="entry_id_yida_field" label="明细行 ID 字段">
            <Input placeholder="用于关联明细行的宜搭字段名" />
          </Form.Item>

          {/* Header Mapping */}
          <Divider orientation="horizontal">主表字段映射</Divider>
          <Form.List name="header_mappings">
            {(fields, { add, remove }) => (
              <>
                {fields.length === 0 ? (
                  <Empty
                    image={Empty.PRESENTED_IMAGE_SIMPLE}
                    description={
                      <>
                        <p style={{ color: '#999', marginBottom: 4 }}>暂无映射配置</p>
                        <p style={{ color: '#999', fontSize: 12 }}>
                          点击「添加映射」开始配置字段对应关系。
                        </p>
                      </>
                    }
                  />
                ) : (
                  fields.map(({ key, name, ...restField }) =>
                    mappingRow(restField, name, remove)
                  )
                )}
                <Form.Item>
                  <Button
                    type="dashed"
                    onClick={() => add()}
                    icon={<PlusOutlined />}
                  >
                    添加映射
                  </Button>
                </Form.Item>
              </>
            )}
          </Form.List>

          {/* Entry Mapping */}
          <Divider orientation="horizontal">明细行字段映射</Divider>
          <Form.List name="entry_mappings">
            {(fields, { add, remove }) => (
              <>
                {fields.length === 0 ? (
                  <Empty
                    image={Empty.PRESENTED_IMAGE_SIMPLE}
                    description={
                      <>
                        <p style={{ color: '#999', marginBottom: 4 }}>暂无映射配置</p>
                        <p style={{ color: '#999', fontSize: 12 }}>
                          点击「添加映射」开始配置字段对应关系。
                        </p>
                      </>
                    }
                  />
                ) : (
                  fields.map(({ key, name, ...restField }) =>
                    mappingRow(restField, name, remove)
                  )
                )}
                <Form.Item>
                  <Button
                    type="dashed"
                    onClick={() => add()}
                    icon={<PlusOutlined />}
                  >
                    添加映射
                  </Button>
                </Form.Item>
              </>
            )}
          </Form.List>

          {/* Actions */}
          <Form.Item style={{ marginTop: 24 }}>
            <Space>
              <Button type="primary" htmlType="submit" loading={loading}>
                保存映射
              </Button>
              <Button onClick={() => navigate('/admin/schemes')}>返回方案列表</Button>
            </Space>
          </Form.Item>
        </Form>
      </Card>
    </div>
  );
}
