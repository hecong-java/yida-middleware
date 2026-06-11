import { useState } from 'react';
import { Outlet, useNavigate, useLocation } from 'react-router-dom';
import ProLayout from '@ant-design/pro-layout';
import {
  DashboardOutlined,
  AppstoreOutlined,
  FileTextOutlined,
  BellOutlined,
  LogoutOutlined,
  RetweetOutlined,
} from '@ant-design/icons';
import { Button, Dropdown, message } from 'antd';
import type { MenuDataItem } from '@ant-design/pro-layout';

const menuItems: MenuDataItem[] = [
  {
    path: '/',
    name: '\u4eea\u8868\u677f',
    icon: <DashboardOutlined />,
  },
  {
    path: '/schemes',
    name: '\u65b9\u6848\u7ba1\u7406',
    icon: <AppstoreOutlined />,
  },
  {
    path: '/writeback-rules',
    name: '\u56de\u5199\u89c4\u5219',
    icon: <RetweetOutlined />,
  },
  {
    path: '/logs',
    name: '\u540c\u6b65\u65e5\u5fd7',
    icon: <FileTextOutlined />,
  },
  {
    path: '/settings/alerts',
    name: '\u544a\u8b66\u8bbe\u7f6e',
    icon: <BellOutlined />,
  },
];

export default function AuthLayout() {
  const navigate = useNavigate();
  const location = useLocation();
  const [collapsed, setCollapsed] = useState(false);
  const username = localStorage.getItem('admin_username') || 'admin';

  const handleLogout = () => {
    localStorage.removeItem('admin_token');
    localStorage.removeItem('admin_username');
    message.success('\u767b\u51fa\u6210\u529f');
    navigate('/login');
  };

  return (
    <ProLayout
      title="YiDa-Kingdee Admin"
      layout="mix"
      collapsed={collapsed}
      onCollapse={setCollapsed}
      location={{ pathname: location.pathname }}
      menuDataRender={() => menuItems}
      menuItemRender={(item, dom) => (
        <div onClick={() => item.path && navigate(item.path)}>{dom}</div>
      )}
      actionsRender={() => [
        <Dropdown
          key="user"
          menu={{
            items: [
              {
                key: 'change-password',
                icon: <LogoutOutlined />,
                label: '\u4fee\u6539\u5bc6\u7801',
                onClick: () => navigate('/change-password'),
              },
              {
                key: 'logout',
                icon: <LogoutOutlined />,
                label: '\u9000\u51fa\u767b\u5f55',
                onClick: handleLogout,
              },
            ],
          }}
        >
          <Button type="text">{username}</Button>
        </Dropdown>,
      ]}
    >
      <Outlet />
    </ProLayout>
  );
}
