import { useParams, Navigate } from 'react-router-dom';
import { message } from 'antd';
import { useEffect } from 'react';

export default function MappingsPage() {
  const { id } = useParams<{ id: string }>();

  useEffect(() => {
    message.info('字段映射已迁移到步骤级别，请在步骤配置中设置。');
  }, []);

  return <Navigate to={`/schemes/${id}/steps`} replace />;
}
