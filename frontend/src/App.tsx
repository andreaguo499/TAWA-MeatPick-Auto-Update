import React, { useState } from 'react';
import { BrowserRouter as Router, Routes, Route, useNavigate, useLocation } from 'react-router-dom';
import { ConfigProvider, Layout, Tabs } from 'antd';
import { FileSearchOutlined, CheckCircleOutlined, EditOutlined } from '@ant-design/icons';
import TaskListView from './components/TaskListView';
import TaskDetailView from './components/TaskDetailView';
import ReviewedDocuments from './components/ReviewedDocuments';
import DraftTasks from './components/DraftTasks';
import 'antd/dist/reset.css';
import './App.css';

const { Header, Content } = Layout;

function MainLayout() {
  const navigate = useNavigate();
  const location = useLocation();
  
  // Determine active tab based on current route
  const getActiveTab = () => {
    if (location.pathname === '/reviewed') return 'reviewed';
    if (location.pathname === '/drafts') return 'drafts';
    if (location.pathname.startsWith('/task/')) {
      // When viewing a task detail, keep the last visited tab active
      // Default to pending for now
      return 'pending';
    }
    return 'pending';
  };

  const handleTabChange = (key: string) => {
    if (key === 'pending') {
      navigate('/');
    } else if (key === 'reviewed') {
      navigate('/reviewed');
    } else if (key === 'drafts') {
      navigate('/drafts');
    }
  };

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Header style={{ background: '#fff', padding: '0 24px', borderBottom: '1px solid #f0f0f0' }}>
        <div style={{ display: 'flex', alignItems: 'center', height: '100%' }}>
          <h1 style={{ margin: 0, marginRight: 24, fontSize: '20px', fontWeight: 'bold' }}>
            📋 Task Review System
          </h1>
          <Tabs
            activeKey={getActiveTab()}
            onChange={handleTabChange}
            items={[
              {
                key: 'pending',
                label: (
                  <span>
                    <FileSearchOutlined />
                    Pending Review
                  </span>
                ),
              },
              {
                key: 'drafts',
                label: (
                  <span>
                    <EditOutlined />
                    Draft Tasks
                  </span>
                ),
              },
              {
                key: 'reviewed',
                label: (
                  <span>
                    <CheckCircleOutlined />
                    Reviewed Documents
                  </span>
                ),
              },
            ]}
          />
        </div>
      </Header>
      <Content style={{ padding: '24px', background: '#f0f2f5' }}>
        <Routes>
          <Route path="/" element={<TaskListView />} />
          <Route path="/task/:taskId" element={<TaskDetailView />} />
          <Route path="/drafts" element={<DraftTasks />} />
          <Route path="/reviewed" element={<ReviewedDocuments />} />
        </Routes>
      </Content>
    </Layout>
  );
}

function App() {
  return (
    <ConfigProvider>
      <Router>
        <MainLayout />
      </Router>
    </ConfigProvider>
  );
}

export default App;
