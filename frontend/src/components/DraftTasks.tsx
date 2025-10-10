import React, { useState, useEffect } from 'react';
import { Table, Tag, Button, Card, Spin, message, Tooltip } from 'antd';
import { ReloadOutlined, EditOutlined } from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { apiService, TaskListItem } from '../services/api';
import dayjs from 'dayjs';

const DraftTasks: React.FC = () => {
  const navigate = useNavigate();
  const [tasks, setTasks] = useState<TaskListItem[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchTasks = async () => {
    try {
      setLoading(true);
      const result = await apiService.getDraftTasks();
      setTasks(result);
    } catch (error) {
      message.error('Failed to fetch draft tasks');
      console.error('Error fetching draft tasks:', error);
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
      render: (text: string) => <code>{text.substring(0, 8)}...</code>
    },
    {
      title: 'File Name',
      dataIndex: ['file_info', 'filename'],
      key: 'filename',
      width: 200,
      ellipsis: true
    },
    {
      title: 'Draft Saved At',
      dataIndex: 'draft_saved_at',
      key: 'draft_saved_at',
      width: 160,
      render: (date: string) => {
        if (!date) return <Tag color="default">N/A</Tag>;
        return (
          <Tooltip title={dayjs(date).format('YYYY-MM-DD HH:mm:ss')}>
            <span>{dayjs(date).format('MM/DD HH:mm')}</span>
          </Tooltip>
        );
      }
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
    {
      title: 'Actions',
      key: 'actions',
      width: 120,
      render: (record: TaskListItem) => (
        <Button 
          type="primary" 
          size="small"
          icon={<EditOutlined />}
          onClick={() => navigate(`/task/${record.task_id}`)}
        >
          Continue
        </Button>
      )
    }
  ];

  return (
    <Card
      title={
        <span>
          📝 Draft Tasks
          <Tag color="orange" style={{ marginLeft: 8 }}>{tasks.length} drafts</Tag>
        </span>
      }
      extra={
        <Button
          type="primary"
          icon={<ReloadOutlined />}
          onClick={fetchTasks}
          loading={loading}
          size="small"
        >
          Refresh
        </Button>
      }
    >
      {loading ? (
        <div style={{ textAlign: 'center', padding: '50px' }}>
          <Spin size="large" />
          <p>Loading draft tasks...</p>
        </div>
      ) : tasks.length === 0 ? (
        <div style={{ textAlign: 'center', padding: '50px', color: '#999' }}>
          <p style={{ fontSize: '16px' }}>No draft tasks found</p>
          <p style={{ fontSize: '14px' }}>Draft tasks will appear here when you save your work in progress</p>
        </div>
      ) : (
        <Table
          columns={columns}
          dataSource={tasks}
          rowKey="task_id"
          pagination={{
            pageSize: 20,
            showSizeChanger: true,
            showTotal: (total) => `Total ${total} draft tasks`,
            pageSizeOptions: ['10', '20', '50', '100']
          }}
          size="small"
        />
      )}
    </Card>
  );
};

export default DraftTasks;





