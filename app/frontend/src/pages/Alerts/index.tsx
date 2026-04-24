import { useEffect, useState } from 'react';
import {
  Card,
  Form,
  Input,
  InputNumber,
  Switch,
  Button,
  Space,
  Typography,
  message,
} from 'antd';
import { SendOutlined } from '@ant-design/icons';
import { alertsApi } from '../../services/api';

const { Title } = Typography;

interface AlertConfig {
  webhook_url: string;
  secret: string;
  aggregation_window_minutes: number;
  enabled: boolean;
}

export default function AlertsPage() {
  const [form] = Form.useForm();
  const [saveLoading, setSaveLoading] = useState(false);
  const [testLoading, setTestLoading] = useState(false);
  const [pageLoading, setPageLoading] = useState(true);

  useEffect(() => {
    fetchConfig();
  }, []);

  const fetchConfig = async () => {
    setPageLoading(true);
    try {
      const res = await alertsApi.getConfig();
      form.setFieldsValue(res.data);
    } catch {
      // Config may not exist yet, show empty form
    } finally {
      setPageLoading(false);
    }
  };

  const onSave = async (values: AlertConfig) => {
    setSaveLoading(true);
    try {
      await alertsApi.updateConfig(values as unknown as Record<string, unknown>);
      message.success('保存成功');
    } catch {
      message.error('操作失败，请稍后重试');
    } finally {
      setSaveLoading(false);
    }
  };

  const onTest = async () => {
    setTestLoading(true);
    try {
      await alertsApi.testAlert();
      message.success('测试消息发送成功');
    } catch {
      message.error('测试消息发送失败，请检查配置');
    } finally {
      setTestLoading(false);
    }
  };

  return (
    <div style={{ maxWidth: 600, margin: '0 auto' }}>
      <Card loading={pageLoading}>
        <Title level={4}>告警设置</Title>
        <Form
          form={form}
          layout="vertical"
          onFinish={onSave}
          initialValues={{
            aggregation_window_minutes: 5,
            enabled: true,
          }}
        >
          <Form.Item
            name="webhook_url"
            label="Webhook URL"
            rules={[{ required: true, message: '请输入 Webhook URL' }]}
          >
            <Input placeholder="钉钉自定义机器人 Webhook 地址" />
          </Form.Item>
          <Form.Item name="secret" label="签名密钥">
            <Input.Password placeholder="钉钉机器人加签密钥（可选）" />
          </Form.Item>
          <Form.Item
            name="aggregation_window_minutes"
            label="聚合窗口（分钟）"
          >
            <InputNumber min={1} style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item name="enabled" label="启用告警" valuePropName="checked">
            <Switch />
          </Form.Item>
          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit" loading={saveLoading}>
                保存配置
              </Button>
              <Button
                icon={<SendOutlined />}
                loading={testLoading}
                onClick={onTest}
              >
                发送测试消息
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Card>
    </div>
  );
}
