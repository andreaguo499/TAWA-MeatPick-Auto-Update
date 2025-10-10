import React, { useState, useEffect } from 'react';
import { Table, Tag, Button, Card, Spin, message, Input, Space, DatePicker, Select } from 'antd';
import { SearchOutlined, DownloadOutlined, EyeOutlined, ReloadOutlined } from '@ant-design/icons';
import { apiService, ReviewedTaskItem } from '../services/api';
import * as XLSX from 'xlsx';
import dayjs from 'dayjs';

const { RangePicker } = DatePicker;
const { Option } = Select;

const ReviewedDocuments: React.FC = () => {
  const [tasks, setTasks] = useState<ReviewedTaskItem[]>([]);
  const [filteredTasks, setFilteredTasks] = useState<ReviewedTaskItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchText, setSearchText] = useState('');
  const [dateRange, setDateRange] = useState<[dayjs.Dayjs | null, dayjs.Dayjs | null]>([null, null]);
  const [actionFilter, setActionFilter] = useState<string>('all');

  const fetchTasks = async () => {
    try {
      setLoading(true);
      const result = await apiService.getReviewedTasks();
      setTasks(result);
      setFilteredTasks(result);
    } catch (error) {
      message.error('Failed to fetch reviewed tasks');
      console.error('Error fetching reviewed tasks:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTasks();
  }, []);

  // Filter tasks based on search, date range, and action
  useEffect(() => {
    let filtered = [...tasks];

    // Text search filter
    if (searchText) {
      const searchLower = searchText.toLowerCase();
      filtered = filtered.filter(task =>
        task.file_info.filename.toLowerCase().includes(searchLower) ||
        task.summary.to_number?.toLowerCase().includes(searchLower) ||
        task.summary.ob_number?.toLowerCase().includes(searchLower) ||
        task.task_id.toLowerCase().includes(searchLower)
      );
    }

    // Date range filter
    if (dateRange[0] && dateRange[1]) {
      const startDate = dateRange[0];
      const endDate = dateRange[1];
      filtered = filtered.filter(task => {
        const reviewedDate = dayjs(task.reviewed_at);
        return reviewedDate.isAfter(startDate) && reviewedDate.isBefore(endDate.add(1, 'day'));
      });
    }

    // Action filter
    if (actionFilter !== 'all') {
      filtered = filtered.filter(task => task.action === actionFilter);
    }

    setFilteredTasks(filtered);
  }, [searchText, dateRange, actionFilter, tasks]);

  const handleExportToExcel = () => {
    if (filteredTasks.length === 0) {
      message.warning('No data to export');
      return;
    }

    try {
      // Prepare data for export
      const exportData = filteredTasks.map(task => ({
        'Task ID': task.task_id,
        'File Name': task.file_info.filename,
        'TO Number': task.summary.to_number || 'N/A',
        'OB Number': task.summary.ob_number || 'N/A',
        'Pages': task.summary.total_pages,
        'Items Count': task.summary.items_count,
        'Action': task.action,
        'Reviewed At': dayjs(task.reviewed_at).format('YYYY-MM-DD HH:mm:ss'),
        'Comments': task.comments || '',
        'Excel File': task.excel_file || ''
      }));

      // Create workbook and worksheet
      const ws = XLSX.utils.json_to_sheet(exportData);
      const wb = XLSX.utils.book_new();
      XLSX.utils.book_append_sheet(wb, ws, 'Reviewed Documents');

      // Auto-size columns
      const colWidths = [
        { wch: 25 }, // Task ID
        { wch: 30 }, // File Name
        { wch: 15 }, // TO Number
        { wch: 15 }, // OB Number
        { wch: 8 },  // Pages
        { wch: 12 }, // Items Count
        { wch: 10 }, // Action
        { wch: 20 }, // Reviewed At
        { wch: 30 }, // Comments
        { wch: 50 }  // Excel File
      ];
      ws['!cols'] = colWidths;

      // Generate filename with timestamp
      const timestamp = dayjs().format('YYYYMMDD_HHmmss');
      const filename = `Reviewed_Documents_${timestamp}.xlsx`;

      // Write and download file
      XLSX.writeFile(wb, filename);
      message.success(`Exported ${filteredTasks.length} records to ${filename}`);
    } catch (error) {
      console.error('Error exporting to Excel:', error);
      message.error('Failed to export data');
    }
  };

  const columns = [
    {
      title: 'Task ID',
      dataIndex: 'task_id',
      key: 'task_id',
      width: 120,
      render: (text: string) => <code style={{ fontSize: '11px' }}>{text.substring(0, 8)}...</code>
    },
    {
      title: 'File Name',
      dataIndex: ['file_info', 'filename'],
      key: 'filename',
      width: 200,
      ellipsis: true
    },
    {
      title: 'TO Number',
      dataIndex: ['summary', 'to_number'],
      key: 'to_number',
      width: 120,
      render: (text: string) => text ? <Tag color="blue">{text}</Tag> : <Tag color="default">N/A</Tag>
    },
    {
      title: 'OB Number',
      dataIndex: ['summary', 'ob_number'],
      key: 'ob_number',
      width: 120,
      render: (text: string) => text ? <Tag color="green">{text}</Tag> : <Tag color="default">N/A</Tag>
    },
    {
      title: 'Pages',
      dataIndex: ['summary', 'total_pages'],
      key: 'total_pages',
      width: 70,
      render: (count: number) => <Tag color="purple">{count}</Tag>
    },
    {
      title: 'Items',
      dataIndex: ['summary', 'items_count'],
      key: 'items_count',
      width: 70,
      render: (count: number) => <Tag color="orange">{count}</Tag>
    },
    {
      title: 'Action',
      dataIndex: 'action',
      key: 'action',
      width: 90,
      render: (action: string) => (
        <Tag color={action === 'approve' ? 'success' : 'error'}>
          {action.toUpperCase()}
        </Tag>
      )
    },
    {
      title: 'Reviewed At',
      dataIndex: 'reviewed_at',
      key: 'reviewed_at',
      width: 160,
      render: (date: string) => dayjs(date).format('YYYY-MM-DD HH:mm')
    },
    {
      title: 'Excel File',
      dataIndex: 'excel_file',
      key: 'excel_file',
      width: 200,
      ellipsis: true,
      render: (file: string) => {
        if (!file) return <Tag color="default">N/A</Tag>;
        const filename = file.split('\\').pop()?.split('/').pop() || file;
        return (
          <span style={{ fontSize: '11px' }} title={file}>
            📄 {filename}
          </span>
        );
      }
    },
    {
      title: 'Actions',
      key: 'actions',
      width: 100,
      render: (record: ReviewedTaskItem) => (
        <Space size="small">
          <Button
            type="link"
            size="small"
            icon={<EyeOutlined />}
            href={`/task/${record.task_id}`}
            target="_blank"
          >
            View
          </Button>
        </Space>
      )
    }
  ];

  return (
    <Card
      title={
        <Space>
          <span>Reviewed Documents</span>
          <Tag color="blue">{filteredTasks.length} records</Tag>
        </Space>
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
      {/* Search and Filter Section */}
      <Space direction="vertical" style={{ width: '100%', marginBottom: 16 }} size="middle">
        <Space wrap>
          <Input
            placeholder="Search by filename, TO, OB, or Task ID"
            prefix={<SearchOutlined />}
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
            style={{ width: 300 }}
            allowClear
          />
          <RangePicker
            value={dateRange as any}
            onChange={(dates) => setDateRange(dates as any)}
            format="YYYY-MM-DD"
            placeholder={['Start Date', 'End Date']}
          />
          <Select
            value={actionFilter}
            onChange={setActionFilter}
            style={{ width: 120 }}
          >
            <Option value="all">All Actions</Option>
            <Option value="approve">Approved</Option>
            <Option value="reject">Rejected</Option>
          </Select>
          <Button
            type="primary"
            icon={<DownloadOutlined />}
            onClick={handleExportToExcel}
            disabled={filteredTasks.length === 0}
          >
            Export to Excel
          </Button>
        </Space>
      </Space>

      {/* Table */}
      {loading ? (
        <div style={{ textAlign: 'center', padding: '50px' }}>
          <Spin size="large" />
          <p>Loading reviewed documents...</p>
        </div>
      ) : (
        <Table
          columns={columns}
          dataSource={filteredTasks}
          rowKey="task_id"
          pagination={{
            pageSize: 20,
            showSizeChanger: true,
            showTotal: (total) => `Total ${total} records`,
            pageSizeOptions: ['10', '20', '50', '100']
          }}
          size="small"
          scroll={{ x: 1200 }}
        />
      )}
    </Card>
  );
};

export default ReviewedDocuments;

