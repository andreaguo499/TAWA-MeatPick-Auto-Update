import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_BASE_URL || 'http://localhost:8000/api';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
});

export interface PageData {
  page_number: number;
  TO: string;
  OB: string;
  ShipTo:string;
  Items: Array<{
    Line_no:number;
    Item: string;
    UOM: string;
    Ordered: number;
    Picked: number;
    Selection: number[];
    Marked: boolean;
  }>;
}

// 轻量级的任务列表项接口，仅包含列表视图所需的基本信息
export interface TaskListItem {
  task_id: string;
  instance_id: string;
  created_at: string;
  file_info: {
    filename: string;
    file_path: string;
  };
  // 摘要信息，不包含完整数据
  summary: {
    total_pages: number;
    to_number?: string;  // 主要的TO号码
    ob_number?: string;  // 主要的OB号码
    items_count: number; // 总物料项目数
  };
  review_reason: string;
  has_draft: boolean;  // 是否有保存的草稿
  draft_saved_at: string;  // 草稿保存时间
}

// 完整的任务数据接口，用于详情视图
export interface TaskData {
  task_id: string;
  instance_id: string;
  created_at: string;
  file_info: {
    filename: string;
    file_path: string;
  };
  pdf_data: string;  // Base64编码的PDF数据
  pages_data: PageData[];  // 每页对应的数据
  total_pages: number;
  review_reason: string;
  current_operation_index: number;
  has_draft: boolean;  // 是否有保存的草稿
  draft_saved_at: string;  // 草稿保存时间
  draft_comments: string;  // 草稿中的评论
}

export interface ReviewSubmission {
  task_id: string;
  corrected_pages_data: PageData[];
  action: 'approve' | 'reject';
  comments?: string;
}

export interface ReviewedTaskItem {
  task_id: string;
  instance_id: string;
  created_at: string;
  reviewed_at: string;
  file_info: {
    filename: string;
    file_path: string;
  };
  summary: {
    total_pages: number;
    to_number?: string;
    ob_number?: string;
    items_count: number;
  };
  action: string;  // "approve" or "reject"
  comments: string;
  excel_file: string;
}

class APIService {
  async getHumanReviewTasks(): Promise<TaskListItem[]> {
    const response = await apiClient.get('/tasks/human-review');
    return response.data.tasks;
  }

  async getReviewedTasks(): Promise<ReviewedTaskItem[]> {
    const response = await apiClient.get('/tasks/reviewed');
    return response.data.tasks;
  }

  async getDraftTasks(): Promise<TaskListItem[]> {
    const response = await apiClient.get('/tasks/drafts');
    return response.data.tasks;
  }

  async getTaskDetail(taskId: string): Promise<TaskData> {
    const response = await apiClient.get(`/tasks/${taskId}`);
    return response.data;
  }

  async submitReview(submission: ReviewSubmission): Promise<any> {
    const response = await apiClient.put(`/tasks/${submission.task_id}/review`, submission);
    return response.data;
  }

  async saveDraft(taskId: string, draft: { corrected_pages_data: PageData[], comments: string }): Promise<any> {
    const response = await apiClient.put(`/tasks/${taskId}/draft`, draft);
    return response.data;
  }

  getFilePreviewUrl(taskId: string): string {
    return `${API_BASE_URL}/files/${taskId}/preview`;
  }
}

export const apiService = new APIService(); 