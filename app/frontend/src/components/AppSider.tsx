import {
  DashboardOutlined,
  AppstoreOutlined,
  FileTextOutlined,
  BellOutlined,
  SyncOutlined,
} from '@ant-design/icons';

export interface MenuItem {
  path: string;
  name: string;
  icon: React.ReactNode;
}

export const menuItems: MenuItem[] = [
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
    icon: <SyncOutlined />,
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
