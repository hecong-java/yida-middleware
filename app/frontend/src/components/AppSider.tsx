import {
  DashboardOutlined,
  AppstoreOutlined,
  FileTextOutlined,
  BellOutlined,
} from '@ant-design/icons';

export interface MenuItem {
  path: string;
  name: string;
  icon: React.ReactNode;
}

export const menuItems: MenuItem[] = [
  {
    path: '/admin/',
    name: '\u4eea\u8868\u677f',
    icon: <DashboardOutlined />,
  },
  {
    path: '/admin/schemes',
    name: '\u65b9\u6848\u7ba1\u7406',
    icon: <AppstoreOutlined />,
  },
  {
    path: '/admin/logs',
    name: '\u540c\u6b65\u65e5\u5fd7',
    icon: <FileTextOutlined />,
  },
  {
    path: '/admin/settings/alerts',
    name: '\u544a\u8b66\u8bbe\u7f6e',
    icon: <BellOutlined />,
  },
];
