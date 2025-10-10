import React, { useState, useEffect } from 'react';
import { Table, Tag, Button, Card, Spin, message, Tooltip } from 'antd';
import { useNavigate } from 'react-router-dom';
import { apiService, TaskListItem } from '../services/api';

const TaskListView: React.FC = () => {
  const navigate = useNavigate();
  const [tasks, setTasks] = useState<TaskListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [pageSize, setPageSize] = useState(10);
  const [currentPage, setCurrentPage] = useState(1);

  const fetchTasks = async () => {
    try {
      setLoading(true);
      const result = await apiService.getHumanReviewTasks();
      setTasks(result);
    } catch (error) {
      message.error('Failed to fetch tasks');
      console.error('Error fetching tasks:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTasks();
  }, []);

  const columns = [
    {
      title: 'Task ID',
      dataIndex: 'task_id',
      key: 'task_id',
      width: 120,
      render: (text: string) => <code>{text}</code>
    },
    {
      title: 'File Name',
      dataIndex: ['file_info', 'filename'],
      key: 'filename',
      width: 200
    },
    {
      title: 'TO Number',
      dataIndex: ['summary', 'to_number'],
      key: 'to_number',
      width: 150,
      ellipsis: true,
      render: (text: string) => {
        if (!text) return <Tag color="default">N/A</Tag>;
        return (
          <Tooltip title={text} placement="topLeft">
            <Tag color="blue" style={{ maxWidth: '130px', overflow: 'hidden', textOverflow: 'ellipsis' }}>
              {text}
            </Tag>
          </Tooltip>
        );
      }
    },
    {
      title: 'OB Number', 
      dataIndex: ['summary', 'ob_number'],
      key: 'ob_number',
      width: 150,
      ellipsis: true,
      render: (text: string) => {
        if (!text) return <Tag color="default">N/A</Tag>;
        return (
          <Tooltip title={text} placement="topLeft">
            <Tag color="green" style={{ maxWidth: '130px', overflow: 'hidden', textOverflow: 'ellipsis' }}>
              {text}
            </Tag>
          </Tooltip>
        );
      }
    },
    {
      title: 'Pages',
      dataIndex: ['summary', 'total_pages'],
      key: 'total_pages',
      width: 80,
      render: (count: number) => <Tag color="purple">{count}</Tag>
    },
    {
      title: 'Items Count',
      dataIndex: ['summary', 'items_count'],
      key: 'items_count',
      width: 100,
      render: (count: number) => <Tag color="orange">{count} items</Tag>
    },
    // {
    //   title: 'Review Reason',
    //   dataIndex: 'review_reason',
    //   key: 'review_reason',
    //   ellipsis: true,
    //   render: (text: string) => (
    //     <span style={{ color: '#ff4d4f' }}>{text}</span>
    //   )
    // },
    {
      title: 'Created At',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 180,
      render: (text: string) => new Date(text).toLocaleString()
    },
    {
      title: 'Action',
      key: 'action',
      width: 100,
      render: (_: any, record: TaskListItem) => (
        <Button 
          type="primary" 
          size="small"
          onClick={() => navigate(`/task/${record.task_id}`)}
        >
          Review
        </Button>
      )
    }
  ];

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '50px' }}>
        <Spin size="large" />
        <p>Loading tasks...</p>
      </div>
    );
  }

  return (
    <div style={{ padding: '20px' }}>
      <Card>
        <div style={{ marginBottom: '16px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <h2>Tasks Requiring Human Review</h2>
          <div>
            <Tag color="red">Total: {tasks.length}</Tag>
            <Button onClick={fetchTasks} style={{ marginLeft: '8px' }}>
              Refresh
            </Button>
          </div>
        </div>
        
        <Table
          columns={columns}
          dataSource={tasks}
          rowKey="task_id"
          pagination={{
            current: currentPage,
            pageSize: pageSize,
            showSizeChanger: true,
            showQuickJumper: true,
            pageSizeOptions: ['10', '20', '50', '100'],
            showTotal: (total) => `Total ${total} tasks`,
            onChange: (page, newPageSize) => {
              setCurrentPage(page);
              if (newPageSize !== pageSize) {
                setPageSize(newPageSize);
                setCurrentPage(1); // 改变每页数量时重置到第一页
              }
            }
          }}
          size="middle"
          scroll={{ x: 1300 }}
        />
      </Card>
    </div>
  );
};

export default TaskListView; 