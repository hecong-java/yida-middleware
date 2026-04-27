import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Button, Table, Tag, Popconfirm, message, Input, Space, Empty } from 'antd';
import { PlusOutlined } from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { schemesApi } from '../../services/api';

interface Scheme {
  id: string;
  name: string;
  yida_form_uuid: string;
  kingdee_api_path: string;
  is_active: boolean;
  updated_at: string;
}

export default function SchemesListPage() {
  const [schemes, setSchemes] = useState<Scheme[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchText, setSearchText] = useState('');
  const navigate = useNavigate();

  useEffect(() => {
    fetchSchemes();
  }, []);

  const fetchSchemes = async () => {
    setLoading(true);
    try {
      const res = await schemesApi.list();
      setSchemes(res.data || []);
    } catch {
      message.error('操作失败，请稍后重试');
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await schemesApi.delete(id);
      message.success('删除成功');
      fetchSchemes();
    } catch {
      message.error('操作失败，请稍后重试');
    }
  };

  const filteredSchemes = searchText
    ? schemes.filter((s) =>
        s.name.toLowerCase().includes(searchText.toLowerCase())
      )
    : schemes;

  const columns: ColumnsType<Scheme> = [
    {
      title: '方案名称',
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
      title: '金蝶 API 路径',
      dataIndex: 'kingdee_api_path',
      key: 'kingdee_api_path',
      ellipsis: true,
    },
    {
      title: '状态',
      dataIndex: 'is_active',
      key: 'is_active',
      width: 100,
      render: (active: boolean) =>
        active ? (
          <Tag color="green">启用</Tag>
        ) : (
          <Tag color="red">停用</Tag>
        ),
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
      width: 300,
      render: (_, record) => (
        <Space size="small">
          <Button
            type="link"
            size="small"
            onClick={() => navigate(`/admin/schemes/${record.id}/edit`)}
          >
            编辑
          </Button>
          <Button
            type="link"
            size="small"
            onClick={() => navigate(`/admin/schemes/${record.id}/mappings`)}
          >
            字段映射
          </Button>
          <Button
            type="link"
            size="small"
            onClick={() => navigate(`/admin/schemes/${record.id}/steps`)}
          >
            步骤配置
          </Button>
          <Popconfirm
            title={`确定删除方案「${record.name}」？删除后关联的同步将无法继续。`}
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

  return (
    <div>
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: 16,
        }}
      >
        <Input.Search
          placeholder="搜索方案名称"
          allowClear
          style={{ width: 300 }}
          onSearch={setSearchText}
          onChange={(e) => {
            if (!e.target.value) setSearchText('');
          }}
        />
        <Button
          type="primary"
          icon={<PlusOutlined />}
          onClick={() => navigate('/admin/schemes/create')}
        >
          新建方案
        </Button>
      </div>

      <Table<Scheme>
        dataSource={filteredSchemes}
        columns={columns}
        rowKey="id"
        loading={loading}
        pagination={false}
        locale={{
          emptyText: (
            <Empty
              description={
                <>
                  <p style={{ color: '#999', marginBottom: 4 }}>暂无方案</p>
                  <p style={{ color: '#999', fontSize: 12 }}>
                    点击「新建方案」创建您的第一个接口调度方案。
                  </p>
                </>
              }
            >
              <Button
                type="primary"
                onClick={() => navigate('/admin/schemes/create')}
              >
                新建方案
              </Button>
            </Empty>
          ),
        }}
      />
    </div>
  );
}
