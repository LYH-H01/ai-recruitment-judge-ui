import React from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import { ConfigProvider, App } from 'antd';
import AppRouter from './app/router';
import './styles/global.css';

const theme = {
  token: {
    colorPrimary: '#1a1a2e',
    colorLink: '#f0b429',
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
    Card: { paddingLG: 20 },
    Table: { headerBg: '#f8f9fc' },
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
