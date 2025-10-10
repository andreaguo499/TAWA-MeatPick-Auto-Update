from enum import Enum
from datetime import datetime
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from bson import ObjectId

class TaskStatus(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    HUMAN = "HUMAN"
    CLOSED = "CLOSED"

class OperationType(str, Enum):
    AUTOMATED_PROCESSING = "AUTOMATED_PROCESSING"
    USER_INTERACTION = "USER_INTERACTION"
    HUMAN_REVIEW = "HUMAN_REVIEW"

class TaskType(str, Enum):
    EMAIL_PROCESSING = "EMAIL_PROCESSING"
    EXCEL_EXTRACTION = "EXCEL_EXTRACTION"
    SAP_INTEGRATION = "SAP_INTEGRATION"
    ARCHIVE_PROCESSING = "ARCHIVE_PROCESSING"
    FILE_PROCESSING = "FILE_PROCESSING"
    SAP_UPLOAD = "SAP_UPLOAD"
    ATTACHMENT_ARCHIVE = "ATTACHMENT_ARCHIVE"
    TICKET_PROCESSING = "TICKET_PROCESSING"

class WorkflowType(str,Enum):
    TICKET_WORKFLOW= "TICKET_WORKFLOW"


class Workflow(BaseModel):
    pass
    



class UpstreamTask(BaseModel):
    task_id: str
    instance_id: str
    runtime_at_consumption: int
    consumed_at: datetime

class DownstreamTask(BaseModel):
    task_id: str
    consumed_at: datetime

class OperationRecord(BaseModel):
    operation_index: int
    operation_id: str
    operation_type: OperationType
    operation_source: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    duration_ms: Optional[int] = None
    status: str
    input_data: Optional[Dict[str, Any]] = None
    output_data: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    logs: Optional[str] = None

class WorkflowTask(BaseModel):
    id: Optional[str] = Field(alias="_id", default=None)
    instance_id: str
    status: TaskStatus
    task_type: TaskType
    current_runtime: int = 1
    operation_history: List[OperationRecord] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    upstream_task: Optional[UpstreamTask] = None
    downstream_tasks: List[DownstreamTask] = []
    
    class Config:
        populate_by_name = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            ObjectId: str
        }

    def add_operation(self, operation: OperationRecord):
        """添加操作记录"""
        operation.operation_index = len(self.operation_history) + 1
        self.operation_history.append(operation)
        self.current_runtime = operation.operation_index
        self.updated_at = datetime.utcnow()
    
    def get_latest_output(self) -> Optional[Dict[str, Any]]:
        """获取最新的输出数据"""
        if self.operation_history:
            return self.operation_history[-1].output_data
        return None
    
    def get_operation_by_index(self, index: int) -> Optional[OperationRecord]:
        """根据索引获取操作记录"""
        for op in self.operation_history:
            if op.operation_index == index:
                return op
        return None 