from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum
from uuid import UUID, uuid4
from pydantic import BaseModel, Field
from typing import Union

class MessageStatus(str, Enum):
    """消息状态枚举"""
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class OperationType(str, Enum):
    AUTOMATED_PROCESSING = "AUTOMATED_PROCESSING"
    USER_INTERACTION = "USER_INTERACTION"
    HUMAN_REVIEW = "HUMAN_REVIEW"

class WorkflowType(str,Enum):
    TICKET_WORKFLOW= "TICKET_WORKFLOW"

class TaskType(str, Enum):
    TICKET_PRE_PROCESSING = "TICKET_PRE_PROCESSING"

class TaskStatus(str, Enum):
    """TICKET_PREPROCESSING 任务状态枚举"""
    PENDING = "PENDING"
    CLOSED = "CLOSED"

class RawData(BaseModel):
    """原始数据，包含PDF路径和提取的原始数据"""
    pdf_path: str = Field(..., description="PDF文件路径")
    extracted_data: Any = Field(..., description="从PDF中提取的原始数据")

class TicketPreprocessingTask(BaseModel):
    """TICKET_PREPROCESSING 独立任务模型"""

    id: UUID = Field(default_factory=uuid4, description="任务唯一标识")
    task_type:TaskType = TaskType.TICKET_PRE_PROCESSING.value
    status: TaskStatus = Field(default=TaskStatus.PENDING, description="任务状态")
    rawdata: RawData = Field(..., description="原始数据，包含PDF路径和提取的原始数据")
    fixed_data: Any = Field(..., description="结构化后的固定数据")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    updated_at: Optional[datetime] = Field(None, description="更新时间")

    class Config:
        use_enum_values = True



class NodeType(str, Enum):
    """节点类型枚举"""
    TICKET = "TICKET"
      
class NodeStatus(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    HUMAN = "HUMAN"
    CLOSED = "CLOSED"

class Message(BaseModel):
    """消息模型"""
    id: UUID = Field(default_factory=uuid4, description="消息唯一标识")
    workflow_id: str = Field(..., description="workflow ID")
    sender_id: str = Field(..., description="发送者ID")
    workflow_type: WorkflowType = Field(..., description="所属工作流类型")
    workflow_node_type: NodeType = Field(..., description="目标节点类型")
    payload: Dict[str, Any] = Field(default_factory=dict, description="消息载荷数据")
    status: MessageStatus = Field(default=MessageStatus.PENDING, description="消息状态")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    updated_at: Optional[datetime] = Field(None, description="更新时间")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="元数据")

    class Config:
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            UUID: lambda v: str(v)
        }


class OperationRecord(BaseModel):
    """操作记录模型"""
    id: UUID = Field(default_factory=uuid4, description="操作记录唯一标识")
    input_message: Message = Field(..., description="输入消息")
    output_messages: Optional[List[Message]] = Field(default=None, description="输出消息列表")
    operation_type: OperationType = Field(..., description="操作类型")
    log_file: Optional[str] = Field(None, description="日志文件路径")
    start_time: datetime = Field(default_factory=datetime.now, description="开始时间")
    end_time: Optional[datetime] = Field(None, description="结束时间")
    duration_ms: Optional[int] = Field(None, description="执行时长（毫秒）")
    status: NodeStatus
    error_message: Optional[str] = Field(None, description="错误信息")
    
    class Config:
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            UUID: lambda v: str(v)
        }


class WorkflowNode(BaseModel):
    """工作流节点模型"""
    id: UUID = Field(default_factory=uuid4, description="节点唯一标识")
    node_type: NodeType = Field(..., description="节点类型")
    workflow_type: WorkflowType = Field(..., description="所属工作流类型")
    name: str = Field(..., description="节点名称")
    description: Optional[str] = Field(None, description="节点描述")
    configuration: Dict[str, Any] = Field(default_factory=dict, description="节点配置")
    operation_history: List[OperationRecord] = Field(default_factory=list, description="操作历史记录")
    status: NodeStatus
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    
    def add_operation_record(self, record: OperationRecord):
        """添加操作记录"""
        self.operation_history.append(record)
    
    def get_latest_operation(self) -> Optional[OperationRecord]:
        """获取最新操作记录"""
        return self.operation_history[-1] if self.operation_history else None
    
    def get_successful_operations(self) -> List[OperationRecord]:
        """获取成功的操作记录"""
        return [op for op in self.operation_history if op.success]
    
    def get_failed_operations(self) -> List[OperationRecord]:
        """获取失败的操作记录"""
        return [op for op in self.operation_history if not op.success]

    class Config:
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            UUID: lambda v: str(v)
        }


class Workflow(BaseModel):
    """工作流模型"""
    id: UUID = Field(default_factory=uuid4, description="工作流唯一标识")
    type: WorkflowType = Field(..., description="工作流类型")
    name: str = Field(..., description="工作流名称")
    description: Optional[str] = Field(None, description="工作流描述")
    context: Dict[str, Any] = Field(default_factory=dict, description="工作流上下文数据")
    workflow_node_instance_ids: List[UUID] = Field(default_factory=list, description="关联的工作流节点实例ID列表")
    is_active: bool = Field(default=True, description="是否激活")
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    updated_at: Optional[datetime] = Field(None, description="更新时间")
    version: str = Field(default="1.0.0", description="版本号")
    
    def add_node_instance(self, node_id: UUID):
        """添加节点实例"""
        if node_id not in self.workflow_node_instance_ids:
            self.workflow_node_instance_ids.append(node_id)
            self.updated_at = datetime.now()
    
    def remove_node_instance(self, node_id: UUID):
        """移除节点实例"""
        if node_id in self.workflow_node_instance_ids:
            self.workflow_node_instance_ids.remove(node_id)
            self.updated_at = datetime.now()
    
    def update_context(self, key: str, value: Any):
        """更新上下文"""
        self.context[key] = value
        self.updated_at = datetime.now()

    class Config:
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            UUID: lambda v: str(v)
        }
