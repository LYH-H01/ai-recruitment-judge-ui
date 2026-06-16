import '@ant-design/v5-patch-for-react-19';
import React from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import { ConfigProvider, App } from 'antd';
import AppRouter from './app/router';
import './styles/global.css';

const theme = {
  token: {
    colorPrimary: '#2563eb',
    colorLink: '#2563eb',
    colorSuccess: '#52c41a',
    colorWarning: '#faad14',
    colorError: '#ff4d4f',
    colorInfo: '#1677ff',
    borderRadius: 8,
    fontFamily: '"Noto Sans SC", -apple-system, BlinkMacSystemFont, sans-serif',
    fontSize: 14,
    controlHeight: 36,
  },
  components: {
    Button: { primaryShadow: 'none' },
    Card: { paddingLG: 20, colorBorderSecondary: '#dbeafe' },
    Input: { activeBorderColor: '#60a5fa', hoverBorderColor: '#93c5fd' },
    Select: { activeBorderColor: '#60a5fa', hoverBorderColor: '#93c5fd' },
    Table: { headerBg: '#f4f8ff', rowHoverBg: '#f8fbff' },
    Tag: { borderRadius: 6 },
  },
};

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <BrowserRouter>
      <ConfigProvider theme={theme}>
        <App>
          <AppRouter />
        </App>
      </ConfigProvider>
    </BrowserRouter>
  </React.StrictMode>,
);
