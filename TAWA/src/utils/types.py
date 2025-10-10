from typing import TypedDict, Optional, Dict, Any, List
from enum import Enum

class Row(TypedDict):
    to_number: str
    to_item: Optional[str]
    ob_number: Optional[str]
    order_qty: float
    picked_qty: float
    uom: str
    site: Optional[str]
    material: Optional[str]

class Decision(TypedDict):
    action: str           # "CONFIRM_POST" | "CONFIRM_POSTWITHDIF" | "CONFIRM_TORECREATE"
    reason: str           # Brief reason
    to_recreate: bool     # Whether to mark for subsequent Phase3/4
    actual_qty: float     # Actual quantity for LT11

class Result(TypedDict):
    success: bool
    code: str
    message: str
    severity: str
    artifacts: Optional[Dict[str, Any]]
    retry_count: Optional[int]
    duration_ms: Optional[int]

class ErrorCode(Enum):
    SUCCESS = "SUCCESS"
    UI_CONTROL_NOT_FOUND = "UI_CONTROL_NOT_FOUND"
    TIMEOUT_OR_NETWORK = "TIMEOUT_OR_NETWORK"
    AUTH_NOT_AUTHORIZED = "AUTH_NOT_AUTHORIZED"
    SYSTEM_ERROR = "SYSTEM_ERROR"
    TO_CONFIRMED = "TO_CONFIRMED"
    TO_NOT_FOUND = "TO_NOT_FOUND"
    INVALID_DATA = "INVALID_DATA"

class Severity(Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    HIGH = "HIGH"
    ERROR = "ERROR"

class Action(Enum):
    CONFIRM_POST = "CONFIRM_POST"
    CONFIRM_POSTWITHDIF = "CONFIRM_POSTWITHDIF"
    CONFIRM_TORECREATE = "CONFIRM_TORECREATE"