import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { 
  Card, 
  Row, 
  Col, 
  Button, 
  Space, 
  Descriptions, 
  Table, 
  Input, 
  InputNumber, 
  message,
  Modal,
  Spin,
  Divider,
  Pagination
} from 'antd';
import { ArrowLeftOutlined, CheckOutlined, CloseOutlined, LeftOutlined, RightOutlined, SaveOutlined } from '@ant-design/icons';
import { apiService, TaskData, ReviewSubmission, PageData } from '../services/api';
import PdfCanvasViewer from './PdfCanvasViewer';
import dayjs from 'dayjs';

// 添加紧凑表格样式
const compactTableStyle = `
  .compact-table .ant-table-thead > tr > th {
    padding: 4px 6px !important;
    font-size: 11px !important;
    line-height: 1.2 !important;
    height: 28px !important;
  }
  .compact-table .ant-table-tbody > tr > td {
    padding: 2px 6px !important;
    height: 26px !important;
    line-height: 1.2 !important;
  }
  .compact-table .ant-table-tbody > tr {
    height: 26px !important;
  }
  .compact-table .ant-input,
  .compact-table .ant-input-number {
    height: 22px !important;
    min-height: 22px !important;
    line-height: 1.2 !important;
    font-size: 11px !important;
    padding: 1px 4px !important;
  }
  .compact-table .ant-input-number-input {
    height: 20px !important;
    padding: 0 4px !important;
  }
`;

// 动态添加样式到head
if (typeof document !== 'undefined') {
  const styleElement = document.createElement('style');
  styleElement.textContent = compactTableStyle;
  if (!document.head.querySelector('style[data-compact-table]')) {
    styleElement.setAttribute('data-compact-table', 'true');
    document.head.appendChild(styleElement);
  }
}

const TaskDetailView: React.FC = () => {
  const { taskId } = useParams<{ taskId: string }>();
  const navigate = useNavigate();
  const [task, setTask] = useState<TaskData | null>(null);
  const [loading, setLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [comments, setComments] = useState('');
  const [editedPagesData, setEditedPagesData] = useState<PageData[]>([]);
  const [originalPagesData, setOriginalPagesData] = useState<PageData[]>([]); // Track original state
  const [currentPage, setCurrentPage] = useState(1);
  const [pdfData, setPdfData] = useState<Uint8Array | null>(null);
  const [hasUnsavedChanges, setHasUnsavedChanges] = useState(false);
  const [showLeaveConfirm, setShowLeaveConfirm] = useState(false);
  const [isSavingDraft, setIsSavingDraft] = useState(false);
  const [draftSavedAt, setDraftSavedAt] = useState<string>('');

  // 将 base64 转换为 Uint8Array
  const base64ToUint8Array = (base64Data: string): Uint8Array | null => {
    try {
      console.log('Converting base64 to Uint8Array, length:', base64Data?.length);
      
      if (!base64Data || base64Data.trim() === '') {
        console.error('PDF data is empty or null');
        return null;
      }

      // 移除可能的data URL前缀
      const cleanBase64 = base64Data.replace(/^data:application\/pdf;base64,/, '');
      
      // 验证base64格式
      const base64Regex = /^[A-Za-z0-9+/]*={0,2}$/;
      if (!base64Regex.test(cleanBase64)) {
        console.error('Invalid base64 format');
        return null;
      }
      
      // 将base64转换为二进制数据
      let binaryString;
      try {
        binaryString = atob(cleanBase64);
      } catch (e) {
        console.error('Failed to decode base64:', e);
        return null;
      }
      
      const bytes = new Uint8Array(binaryString.length);
      for (let i = 0; i < binaryString.length; i++) {
        bytes[i] = binaryString.charCodeAt(i);
      }
      
      // 验证PDF header
      const pdfHeader = new Uint8Array([0x25, 0x50, 0x44, 0x46]); // %PDF
      const hasValidHeader = pdfHeader.every((byte, index) => bytes[index] === byte);
      
      if (!hasValidHeader) {
        console.error('Invalid PDF header, first 10 bytes:', bytes.slice(0, 10));
        return null;
      }
      
      console.log('PDF Uint8Array created successfully, size:', bytes.length, 'bytes');
      return bytes;
    } catch (error) {
      console.error('Error converting base64 to Uint8Array:', error);
      return null;
    }
  };

  useEffect(() => {
    const fetchTaskDetail = async () => {
      if (!taskId) return;
      
      try {
        setLoading(true);
        console.log('Fetching task detail for ID:', taskId);
        
        const result = await apiService.getTaskDetail(taskId);
        console.log('Task detail received:', {
          task_id: result.task_id,
          total_pages: result.total_pages,
          pdf_data_length: result.pdf_data?.length,
          pages_data_count: result.pages_data?.length
        });
        
        setTask(result);
        // 深拷贝页面数据用于编辑
        const pagesCopy = result.pages_data.map(page => ({
          ...page,
          Items: page.Items.map(item => ({ ...item }))
        }));
        setEditedPagesData(pagesCopy);
        // Store original state to track which items were originally marked
        setOriginalPagesData(result.pages_data.map(page => ({
          ...page,
          Items: page.Items.map(item => ({ ...item }))
        })));
        
        // Load draft data if available
        if (result.has_draft && result.draft_saved_at) {
          console.log('Loading draft data:', {
            has_draft: result.has_draft,
            draft_saved_at: result.draft_saved_at,
            pages_data_length: result.pages_data?.length,
            total_pages: result.total_pages
          });
          setDraftSavedAt(result.draft_saved_at);
          setComments(result.draft_comments || '');
          // Reset to page 1 when loading draft to ensure proper display
          setCurrentPage(1);
          message.info('Draft loaded - Continue editing from where you left off', 3);
        }
        
        // 转换 PDF 数据为 Uint8Array
        if (result.pdf_data) {
          console.log('Converting PDF data...');
          const pdfBytes = base64ToUint8Array(result.pdf_data);
          if (pdfBytes) {
            console.log('PDF data converted successfully');
            setPdfData(pdfBytes);
          } else {
            console.error('Failed to convert PDF data');
            message.error('Invalid PDF data format');
          }
        } else {
          console.error('No PDF data received');
          message.error('No PDF data available');
        }
      } catch (error) {
        console.error('Error fetching task detail:', error);
        message.error('Failed to fetch task details');
      } finally {
        setLoading(false);
      }
    };

    fetchTaskDetail();
  }, [taskId]);

  // 页面关闭前确认
  useEffect(() => {
    const handleBeforeUnload = (e: BeforeUnloadEvent) => {
      if (hasUnsavedChanges) {
        e.preventDefault();
        e.returnValue = '您有未保存的更改，确定要离开此页面吗？';
        return '您有未保存的更改，确定要离开此页面吗？';
      }
    };

    window.addEventListener('beforeunload', handleBeforeUnload);
    
    return () => {
      window.removeEventListener('beforeunload', handleBeforeUnload);
    };
  }, [hasUnsavedChanges]);

  const handlePageChange = (page: number) => {
    setCurrentPage(page);
  };

  const handleBackToList = () => {
    console.log('handleBackToList called, hasUnsavedChanges:', hasUnsavedChanges);
    
    if (hasUnsavedChanges) {
      console.log('Showing confirmation modal...');
      setShowLeaveConfirm(true);
    } else {
      console.log('No unsaved changes, navigating directly');
      navigate('/');
    }
  };

  const handleConfirmLeave = () => {
    console.log('User confirmed to leave');
    setHasUnsavedChanges(false);
    setShowLeaveConfirm(false);
    navigate('/');
  };

  const handleCancelLeave = () => {
    console.log('User cancelled leaving');
    setShowLeaveConfirm(false);
  };

  const handleCurrentPageDataChange = (field: 'TO' | 'OB'|'ShipTo', value: string) => {
    const newPagesData = [...editedPagesData];
    const pageIndex = currentPage - 1;
    if (newPagesData[pageIndex]) {
      newPagesData[pageIndex] = { ...newPagesData[pageIndex], [field]: value };
      setEditedPagesData(newPagesData);
      setHasUnsavedChanges(true);
    }
  };

  const handleItemChange = (itemIndex: number, field: string, value: any) => {
    const newPagesData = [...editedPagesData];
    const pageIndex = currentPage - 1;
    if (newPagesData[pageIndex]) {
      const newItems = [...newPagesData[pageIndex].Items];
      // Update the field and automatically mark as confirmed (Marked = false)
      newItems[itemIndex] = { 
        ...newItems[itemIndex], 
        [field]: value,
        Marked: false  // Auto-confirm when user edits
      };
      newPagesData[pageIndex] = { ...newPagesData[pageIndex], Items: newItems };
      setEditedPagesData(newPagesData);
      setHasUnsavedChanges(true);
    }
  };

  // Add function to handle selection click and auto-fill Picked value
  const handleSelectionClick = (itemIndex: number, selectionValue: number) => {
    handleItemChange(itemIndex, 'Picked', selectionValue);
  };

  const handleSaveDraft = async () => {
    if (!taskId || !editedPagesData.length) {
      message.warning('No data to save');
      return;
    }

    setIsSavingDraft(true);
    try {
      console.log('Saving draft with data:', {
        taskId,
        pages_count: editedPagesData.length,
        total_items: editedPagesData.reduce((sum, page) => sum + (page.Items?.length || 0), 0),
        comments_length: comments.length
      });
      
      const draft = {
        corrected_pages_data: editedPagesData,
        comments: comments
      };

      const result = await apiService.saveDraft(taskId, draft);
      
      if (result.success) {
        setDraftSavedAt(result.saved_at);
        setHasUnsavedChanges(false);
        
        if (result.was_reopened) {
          message.success('Draft saved! Task has been reopened and moved to Pending Review.', 4);
          // Optionally navigate back to pending review list after a delay
          setTimeout(() => {
            navigate('/');
          }, 2000);
        } else {
          message.success('Draft saved successfully!', 2);
        }
      } else {
        message.error(result.message || 'Failed to save draft');
      }
    } catch (error) {
      console.error('Error saving draft:', error);
      message.error('Failed to save draft');
    } finally {
      setIsSavingDraft(false);
    }
  };



  const handleSubmit = async (action: 'approve' | 'reject') => {
    console.log('handleSubmit called with action:', action);
    console.log('taskId:', taskId);
    console.log('editedPagesData length:', editedPagesData.length);
    
    if (!taskId || !editedPagesData.length) {
      console.log('Early return: missing taskId or editedPagesData');
      message.warning('Missing task data, please refresh the page');
      return;
    }

    setIsSubmitting(true);
    try {
      const submission: ReviewSubmission = {
        task_id: taskId,
        corrected_pages_data: editedPagesData,
        action: action,
        comments: comments
      };

      console.log('Submitting review:', submission);
      const result = await apiService.submitReview(submission);
      console.log('Submit result:', result);
      
      if (result.success) {
        // Show the message from backend which includes the Excel filename
        message.success(result.message || `Task ${action === 'approve' ? 'approved' : 'rejected'} successfully!`, 8);
        setHasUnsavedChanges(false);
        navigate('/');
      } else {
        message.error(result.message || 'Submission failed');
      }
    } catch (error) {
      console.error('Error submitting review:', error);
      const errorMessage = error instanceof Error ? error.message : 'Network error occurred';
      message.error(errorMessage);
    } finally {
      setIsSubmitting(false);
    }
  };

  const confirmSubmit = (action: 'approve' | 'reject') => {
    console.log('confirmSubmit called with action:', action);
    
    // 尝试直接调用handleSubmit，绕过Modal确认
    if (window.confirm(`Are you sure you want to ${action} this task?`)) {
      console.log('Native confirm approved, calling handleSubmit');
      handleSubmit(action);
      return;
    }
    
    // 如果需要使用Antd Modal，尝试不同的配置
    try {
      console.log('Creating Antd Modal...');
      const modal = Modal.confirm({
        title: `Confirm ${action === 'approve' ? 'Approval' : 'Rejection'}`,
        content: `Are you sure you want to ${action} this task?`,
        zIndex: 9999,
        centered: true,
        maskClosable: false,
        keyboard: true,
        onOk: () => {
          console.log('Modal confirmed, calling handleSubmit');
          handleSubmit(action);
        },
        onCancel: () => {
          console.log('Modal canceled');
        },
        afterClose: () => {
          console.log('Modal closed');
        }
      });
      console.log('Modal created:', modal);
    } catch (error) {
      console.error('Error creating modal:', error);
      // 回退到native confirm
      if (window.confirm(`Are you sure you want to ${action} this task?`)) {
        handleSubmit(action);
      }
    }
  };

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '50px' }}>
        <Spin size="large" />
        <p>Loading task details...</p>
      </div>
    );
  }

  if (!task || !editedPagesData.length) {
    return (
      <Card style={{ margin: '20px' }}>
        <p style={{ color: 'red' }}>Task not found</p>
        <Button onClick={() => navigate('/')}>Back to List</Button>
      </Card>
    );
  }

  const currentPageData = editedPagesData[currentPage - 1];

  return (
    <div style={{ padding: '20px' }}>
      {/* Header */}
      <Card style={{ marginBottom: '20px' }}>
        <Space>
          <Button 
            icon={<ArrowLeftOutlined />} 
            onClick={(e) => {
              console.log('Back to List button clicked');
              e.preventDefault();
              handleBackToList();
            }}
            style={{
              borderColor: hasUnsavedChanges ? '#ff4d4f' : undefined,
              color: hasUnsavedChanges ? '#ff4d4f' : undefined
            }}
          >
            Back to List
            {hasUnsavedChanges && <span style={{ fontSize: '10px', marginLeft: '4px' }}>*</span>}
          </Button>
          <Divider type="vertical" />
          <h2 style={{ margin: 0 }}>Task Review: {task.task_id}</h2>
        </Space>
      </Card>

      {/* Top Row: Task Info and Comments/Actions */}
      <Row gutter={[16, 16]} style={{ marginBottom: '16px' }}>
        {/* Left: Task Info */}
        <Col xs={24} lg={12}>
          <Card title="Task Information" size="small" style={{ height: '160px' }}>
            <Descriptions column={1} size="small" style={{ fontSize: '12px' }}>
              <Descriptions.Item label="File" labelStyle={{ fontSize: '11px', padding: '2px 0' }} contentStyle={{ fontSize: '11px', padding: '2px 0' }}>
                {task.file_info.filename}
              </Descriptions.Item>
              <Descriptions.Item label="Instance" labelStyle={{ fontSize: '11px', padding: '2px 0' }} contentStyle={{ fontSize: '11px', padding: '2px 0' }}>
                {task.instance_id}
              </Descriptions.Item>
              <Descriptions.Item label="Reason" labelStyle={{ fontSize: '11px', padding: '2px 0' }} contentStyle={{ fontSize: '11px', padding: '2px 0' }}>
                <span style={{ color: '#ff4d4f', fontSize: '11px' }}>{task.review_reason}</span>
              </Descriptions.Item>
            </Descriptions>
          </Card>
        </Col>

        {/* Right: Comments and Actions */}
        <Col xs={24} lg={12}>
          <Card 
            title={
              <Space>
                <span>Comments & Actions</span>
                {hasUnsavedChanges && (
                  <span style={{ color: '#ff4d4f', fontSize: '12px' }}>
                    (有未保存的更改)
                  </span>
                )}
                {draftSavedAt && !hasUnsavedChanges && (
                  <span style={{ color: '#52c41a', fontSize: '11px' }}>
                    Last saved: {dayjs(draftSavedAt).format('MM/DD HH:mm')}
                  </span>
                )}
              </Space>
            } 
            size="small"
            style={{ height: '160px' }}
          >
            <Row gutter={[8, 8]}>
              <Col span={24}>
                <Input.TextArea
                  value={comments}
                  onChange={(e) => {
                    setComments(e.target.value);
                    setHasUnsavedChanges(true);
                  }}
                  placeholder="Comments..."
                  rows={2}
                  size="small"
                />
              </Col>
              <Col span={24}>
                <Space style={{ width: '100%', justifyContent: 'center' }} size="small">
                  <Button
                    icon={<SaveOutlined />}
                    onClick={handleSaveDraft}
                    loading={isSavingDraft}
                    size="small"
                    disabled={!hasUnsavedChanges}
                  >
                    Save Draft
                  </Button>
                  <Button
                    type="primary"
                    icon={<CheckOutlined />}
                    onClick={() => confirmSubmit('approve')}
                    loading={isSubmitting}
                    size="small"
                  >
                    Approve
                  </Button>
                  <Button
                    danger
                    icon={<CloseOutlined />}
                    onClick={() => confirmSubmit('reject')}
                    loading={isSubmitting}
                    size="small"
                  >
                    Reject
                  </Button>
                </Space>
              </Col>
            </Row>
          </Card>
        </Col>
      </Row>

      {/* Main Content Row */}
      <Row gutter={[16, 16]}>
        {/* Left Column: PDF Preview */}
        <Col xs={24} lg={12}>
          <Card 
            title={
              <Space>
                <span>PDF Preview</span>
                <Divider type="vertical" />
                <span style={{ fontSize: '14px', fontWeight: 'normal' }}>
                  Page {currentPage} of {task.total_pages}
                </span>
              </Space>
            } 
            style={{ height: '700px' }}
            extra={
              <Space>
                <Button 
                  icon={<LeftOutlined />} 
                  disabled={currentPage <= 1}
                  onClick={() => handlePageChange(currentPage - 1)}
                  size="small"
                />
                <Button 
                  icon={<RightOutlined />} 
                  disabled={currentPage >= task.total_pages}
                  onClick={() => handlePageChange(currentPage + 1)}
                  size="small"
                />
              </Space>
            }
          >
            <div style={{ 
              height: '600px', 
              overflow: 'auto', 
              textAlign: 'center',
              display: 'flex',
              flexDirection: 'column',
              justifyContent: 'center',
              alignItems: 'center'
            }}>
              {!pdfData ? (
                <div style={{ padding: '50px', color: '#ff4d4f' }}>
                  <p>Error: Unable to load PDF document</p>
                  <p style={{ fontSize: '12px', color: '#666' }}>
                    PDF data may be corrupted or invalid
                  </p>
                </div>
              ) : (
                <PdfCanvasViewer 
                  pdfData={pdfData} 
                  initialPage={currentPage}
                  onPageChange={handlePageChange}
                  width={480}
                />
              )}
            </div>
          </Card>
        </Col>

        {/* Right Column: Order Data */}
        <Col xs={24} lg={12}>
          <Space direction="vertical" style={{ width: '100%' }} size="small">
            {/* Current Page Data */}
            {currentPageData && (
              <>
                {/* Header Fields */}
                <Card title={`Page ${currentPage} - Order Information`} size="small" style={{ height: '120px' }}>
                  <Row gutter={[6, 4]}>
                    <Col span={7}>
                      <div style={{ marginBottom: '3px' }}>
                        <label style={{ fontSize: '11px', fontWeight: '500' }}>TO Number:</label>
                      </div>
                      <Input
                        value={currentPageData.TO || ''}
                        onChange={(e) => handleCurrentPageDataChange('TO', e.target.value)}
                        placeholder="TO Number"
                        size="small"
                      />
                    </Col>
                    <Col span={7}>
                      <div style={{ marginBottom: '3px' }}>
                        <label style={{ fontSize: '11px', fontWeight: '500' }}>OB Number:</label>
                      </div>
                      <Input
                        value={currentPageData.OB || ''}
                        onChange={(e) => handleCurrentPageDataChange('OB', e.target.value)}
                        placeholder="OB Number"
                        size="small"
                      />
                    </Col>
                    <Col span={10}>
                      <div style={{ marginBottom: '3px' }}>
                        <label style={{ fontSize: '11px', fontWeight: '500' }}>Ship To:</label>
                      </div>
                      <Input
                        value={currentPageData['ShipTo'] || ''}
                        onChange={(e) => handleCurrentPageDataChange('ShipTo', e.target.value)}
                        placeholder="Ship To Address"
                        size="small"
                      />
                    </Col>
                  </Row>
                </Card>

                {/* Items Table */}
                <Card title={`Page ${currentPage} - Items`} size="small" style={{ height: '580px' }}>
                  <div style={{ height: '520px', overflow: 'auto' }}>
                                        <Table
                      columns={[
                        {
                          title: '!',
                          dataIndex: 'Marked',
                          key: 'Marked',
                          width: 30,
                          align: 'center' as const,
                          render: (marked: boolean, record: any, index: number) => {
                            const pageIndex = currentPage - 1;
                            const currentItem = currentPageData?.Items[index];
                            const originalItem = originalPagesData[pageIndex]?.Items[index];
                            
                            const currentMarked = currentItem?.Marked ?? record.Marked;
                            const originalMarked = originalItem?.Marked ?? false;
                            
                            // Show "!" if currently marked
                            if (currentMarked) {
                              return (
                                <span 
                                  style={{ color: '#ff4d4f', fontWeight: 'bold', fontSize: '14px' }}
                                  title="Needs Review"
                                >
                                  !
                                </span>
                              );
                            }
                            
                            // Show "✅" if originally marked but now confirmed (user edited it)
                            if (!currentMarked && originalMarked) {
                              return (
                                <span 
                                  style={{ color: '#52c41a', fontSize: '16px' }}
                                  title="Confirmed by user"
                                >
                                  ✅
                                </span>
                              );
                            }
                            
                            // Otherwise show nothing (was never marked)
                            return null;
                          }
                        },
                        {
                          title: 'Line#',
                          dataIndex: 'Line_no',
                          key: 'Line_no',
                          width: 60,
                          align: 'center' as const,
                          render: (text: number, record: any, index: number) => (
                            <span style={{ fontSize: '11px' }}>
                              {currentPageData?.Items[index]?.Line_no || text || (index + 1)}
                            </span>
                          )
                        },
                        {
                          title: 'Item Code',
                          dataIndex: 'Item',
                          key: 'Item',
                          render: (text: string, record: any, index: number) => (
                            <Input
                              value={currentPageData?.Items[index]?.Item || text}
                              onChange={(e) => handleItemChange(index, 'Item', e.target.value)}
                              size="small"
                            />
                          )
                        },
                        {
                          title: 'UOM',
                          dataIndex: 'UOM',
                          key: 'UOM',
                          width: 80,
                          render: (text: string, record: any, index: number) => (
                            <Input
                              value={currentPageData?.Items[index]?.UOM || text}
                              onChange={(e) => handleItemChange(index, 'UOM', e.target.value)}
                              size="small"
                            />
                          )
                        },
                        {
                          title: 'Image',
                          dataIndex: 'Image',
                          key: 'Image',
                          width: 100,
                          render: (text: string, record: any, index: number) => {
                            // Use row number (index + 1) instead of Line_no
                            // because images are saved as row1, row2, row3... for each page
                            const rowNumber = index + 1;
                            const filename = task.file_info.filename.replace('.pdf', '');
                            // Use absolute URL to point to the API server (port 8000)
                            const API_BASE_URL = process.env.REACT_APP_API_BASE_URL || 'http://localhost:8000/api';
                            const imagePath = `${API_BASE_URL}/images/${filename}/picked_crop_${filename}_page${currentPage}_row${rowNumber}`;

                            return (
                              <img
                                src={imagePath}
                                alt={`Row ${rowNumber}`}
                                style={{
                                  maxWidth: '80px',
                                  maxHeight: '40px',
                                  objectFit: 'contain',
                                  cursor: 'pointer'
                                }}
                                onClick={() => {
                                  Modal.info({
                                    title: `Cropped Image - Page ${currentPage}, Row ${rowNumber}`,
                                    content: (
                                      <div style={{ textAlign: 'center' }}>
                                        <img
                                          src={imagePath}
                                          alt={`Row ${rowNumber}`}
                                          style={{
                                            maxWidth: '100%',
                                            maxHeight: '500px',
                                            objectFit: 'contain'
                                          }}
                                        />
                                      </div>
                                    ),
                                    width: 600,
                                    okText: 'Close'
                                  });
                                }}
                                onError={(e) => {
                                  // Hide broken image icon and show placeholder text
                                  const target = e.target as HTMLImageElement;
                                  target.style.display = 'none';
                                  console.error('Failed to load image:', imagePath);
                                }}
                              />
                            );
                          }
                        },
                        {
                          title: 'Selection',
                          dataIndex: 'Selection',
                          key: 'Selection',
                          width: 120,
                          render: (selection: number[], record: any, index: number) => {
                            const item = currentPageData?.Items[index];
                            const uom = item?.UOM || record.UOM;
                            
                            // Don't render if UOM is CV or selection is empty
                            if (uom === 'CV' || !selection || !Array.isArray(selection) || selection.length === 0) {
                              return null;
                            }
                            
                            return (
                              <Space size="small" wrap>
                                {selection.map((value, selIndex) => (
                                  <Button
                                    key={selIndex}
                                    size="small"
                                    type="default"
                                    onClick={() => handleSelectionClick(index, value)}
                                    style={{
                                      fontSize: '10px',
                                      padding: '0 4px',
                                      height: '20px',
                                      lineHeight: '18px'
                                    }}
                                  >
                                    {value}
                                  </Button>
                                ))}
                              </Space>
                            );
                          }
                        },
                        {
                          title: 'Ordered',
                          dataIndex: 'Ordered',
                          key: 'Ordered',
                          width: 100,
                          render: (text: number, record: any, index: number) => (
                            <InputNumber
                              value={currentPageData?.Items[index]?.Ordered || text}
                              onChange={(value) => handleItemChange(index, 'Ordered', value)}
                              precision={2}
                              min={0}
                              size="small"
                            />
                          )
                        },
                        {
                          title: 'Picked',
                          dataIndex: 'Picked',
                          key: 'Picked',
                          width: 100,
                          render: (text: number, record: any, index: number) => (
                            <InputNumber
                              value={currentPageData?.Items[index]?.Picked || text}
                              onChange={(value) => handleItemChange(index, 'Picked', value)}
                              precision={2}
                              min={0}
                              size="small"
                            />
                          )
                        }
                      ]}
                      dataSource={currentPageData.Items || []}
                      rowKey={(record) => `${currentPage}-${record.Item || Math.random()}`}

                      pagination={false}
                      size="small"
                      className="compact-table"
                    />
                  </div>
                </Card>
              </>
            )}
          </Space>
        </Col>
      </Row>

      {/* 离开确认弹窗 */}
      <Modal
        title="确认离开"
        open={showLeaveConfirm}
        onOk={handleConfirmLeave}
        onCancel={handleCancelLeave}
        okText="确认离开"
        cancelText="取消"
        centered
        zIndex={1000}
        maskClosable={false}
      >
        <p>您有未保存的更改，确定要离开此页面吗？</p>
      </Modal>
    </div>
  );
};

export default TaskDetailView; 