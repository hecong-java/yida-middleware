import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  Card,
  Form,
  Input,
  Button,
  Select,
  message,
  Space,
  Divider,
  Typography,
} from 'antd';
import { schemesApi } from '../../services/api';

const { Title } = Typography;

interface SchemeFormValues {
  name: string;
  description?: string;
  yida_app_type: string;
  yida_form_uuid: string;
  yida_system_token: string;
  yida_user_id: string;
  is_active?: boolean;
}

export default function SchemeCreatePage() {
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [pageLoading, setPageLoading] = useState(false);
  const navigate = useNavigate();
  const { id } = useParams<{ id: string }>();
  const isEdit = Boolean(id);

  useEffect(() => {
    if (isEdit && id) {
      fetchScheme(id);
    }
  }, [id]);

  const fetchScheme = async (schemeId: string) => {
    setPageLoading(true);
    try {
      const res = await schemesApi.get(schemeId);
      const data = res.data;
      form.setFieldsValue(data);
    } catch {
      message.error('操作失败，请稍后重试');
      navigate('/schemes');
    } finally {
      setPageLoading(false);
    }
  };

  const onFinish = async (values: SchemeFormValues) => {
    setLoading(true);
    try {
      const payload: Record<string, unknown> = {
        ...values,
        is_active: values.is_active ?? true,
      };

      if (isEdit && id) {
        await schemesApi.update(id, payload);
      } else {
        await schemesApi.create(payload);
      }
      message.success('保存成功');
      navigate('/schemes');
    } catch {
      message.error('操作失败，请稍后重试');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ maxWidth: 800, margin: '0 auto' }}>
      <Card loading={pageLoading}>
        <Title level={4}>{isEdit ? '编辑方案' : '新建方案'}</Title>
        <Form
          form={form}
          layout="vertical"
          onFinish={onFinish}
          initialValues={{
            is_active: true,
          }}
        >
          {/* Section 1: Basic Info */}
          <Divider orientation="horizontal">基本信息</Divider>
          <Form.Item
            name="name"
            label="方案名称"
            rules={[{ required: true, message: '请输入方案名称' }]}
          >
            <Input placeholder="例如：采购订单同步" />
          </Form.Item>
          <Form.Item name="description" label="描述">
            <Input.TextArea rows={2} placeholder="方案用途说明" />
          </Form.Item>

          {/* Section 2: YiDa Config */}
          <Divider orientation="horizontal">宜搭配置</Divider>
          <Form.Item
            name="yida_app_type"
            label="应用类型"
            rules={[{ required: true, message: '请选择应用类型' }]}
          >
            <Select placeholder="选择应用类型">
              <Select.Option value="default">普通表单</Select.Option>
              <Select.Option value="process">流程表单</Select.Option>
            </Select>
          </Form.Item>
          <Form.Item
            name="yida_form_uuid"
            label="表单 UUID"
            rules={[{ required: true, message: '请输入表单 UUID' }]}
          >
            <Input placeholder="宜搭表单的唯一标识" />
          </Form.Item>
          <Form.Item
            name="yida_system_token"
            label="System Token"
            rules={[{ required: true, message: '请输入 System Token' }]}
          >
            <Input.Password placeholder="宜搭表单的系统令牌" />
          </Form.Item>
          <Form.Item
            name="yida_user_id"
            label="用户 ID"
            rules={[{ required: true, message: '请输入用户 ID' }]}
          >
            <Input placeholder="宜搭平台的用户标识" />
          </Form.Item>

          {/* Actions */}
          <Form.Item style={{ marginTop: 24 }}>
            <Space>
              <Button type="primary" htmlType="submit" loading={loading}>
                保存方案
              </Button>
              <Button onClick={() => navigate('/schemes')}>取消</Button>
            </Space>
          </Form.Item>
        </Form>
      </Card>
    </div>
  );
}
