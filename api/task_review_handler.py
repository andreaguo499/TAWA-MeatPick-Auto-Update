from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum
from datetime import datetime
import asyncio
import random
import os
from loguru import logger
from bson import ObjectId

from config.database import db_config
from models.type import TaskStatus,TaskType,TicketPreprocessingTask

class APIMode(Enum):
    MOCK = "mock"
    DATABASE = "database"

@dataclass
class PickingOrderData:
    """Picking order data structure"""
    TO: str  # Transfer Order number
    OB: str  # Outbound delivery number
    Items: List[Dict[str, Any]]  # Material items list

@dataclass
class PageData:
    """Single page data structure"""
    page_number: int
    TO: str  # Transfer Order number
    OB: str  # Outbound delivery number
    Items: List[Dict[str, Any]]  # Material items list for this page

@dataclass
class TaskReviewData:
    task_id: str
    instance_id: str
    created_at: str
    file_info: Dict[str, Any]
    pdf_data: str  # Base64 encoded PDF data
    pages_data: List[PageData]  # Data corresponding to each page
    total_pages: int
    review_reason: str
    current_operation_index: int

@dataclass
class ReviewSubmission:
    task_id: str
    corrected_pages_data: List[PageData]  # Corrected page data
    action: str  # "approve" or "reject"
    comments: Optional[str] = None

class TaskReviewAPIHandler(ABC):
    """Abstract base class for handling task review related API calls"""
    
    @abstractmethod
    async def get_human_review_tasks(self) -> List[Dict[str, Any]]:
        """Get all tasks that need human review"""
        pass
    
    @abstractmethod
    async def get_reviewed_tasks(self) -> List[Dict[str, Any]]:
        """Get all tasks that have been reviewed"""
        pass
    
    @abstractmethod
    async def get_draft_tasks(self) -> List[Dict[str, Any]]:
        """Get all tasks with drafts"""
        pass
    
    @abstractmethod 
    async def get_task_detail(self, task_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed information for a specific task"""
        pass
    
    @abstractmethod
    async def submit_review(self, submission: Dict[str, Any]) -> Dict[str, Any]:
        """Submit review results"""
        pass
    
    @abstractmethod
    async def save_draft(self, draft: Dict[str, Any]) -> Dict[str, Any]:
        """Save review draft"""
        pass

class MockTaskReviewAPIHandler(TaskReviewAPIHandler):
    """Mock data handler for frontend development and testing"""
    
    def __init__(self):
        self.mock_tasks = self._generate_mock_data()
    
    async def get_human_review_tasks(self) -> List[Dict[str, Any]]:
        await asyncio.sleep(0.5)  # Simulate network latency
        return [self._task_to_list_item_dict(task) for task in self.mock_tasks]
    
    async def get_reviewed_tasks(self) -> List[Dict[str, Any]]:
        await asyncio.sleep(0.5)  # Simulate network latency
        # In mock mode, return empty list or some sample reviewed tasks
        return []
    
    async def get_draft_tasks(self) -> List[Dict[str, Any]]:
        await asyncio.sleep(0.5)  # Simulate network latency
        # In mock mode, return empty list
        return []
    
    async def save_draft(self, draft: Dict[str, Any]) -> Dict[str, Any]:
        await asyncio.sleep(0.3)
        return {
            "success": True,
            "message": "Draft saved successfully",
            "task_id": draft["task_id"],
            "saved_at": datetime.utcnow().isoformat()
        }
    
    def _task_to_list_item_dict(self, task: TaskReviewData) -> Dict[str, Any]:
        """Convert to lightweight list item data without PDF data and detailed page data"""
        # Calculate summary statistics
        all_items = []
        to_numbers = set()
        ob_numbers = set()
        
        for page in task.pages_data:
            all_items.extend(page.Items)
            if page.TO:
                to_numbers.add(page.TO)
            if page.OB:
                ob_numbers.add(page.OB)
        
        return {
            "task_id": task.task_id,
            "instance_id": task.instance_id,
            "created_at": task.created_at,
            "file_info": task.file_info,
            "summary": {
                "total_pages": task.total_pages,
                "to_number": list(to_numbers)[0] if to_numbers else None,
                "ob_number": list(ob_numbers)[0] if ob_numbers else None,
                "items_count": len(all_items)
            },
            "review_reason": task.review_reason
        }
    
    async def get_task_detail(self, task_id: str) -> Optional[Dict[str, Any]]:
        await asyncio.sleep(0.3)
        for task in self.mock_tasks:
            if task.task_id == task_id:
                return self._task_to_dict(task)
        return None
    
    async def submit_review(self, submission: Dict[str, Any]) -> Dict[str, Any]:
        await asyncio.sleep(0.8)
        return {
            "success": True,
            "message": "Review submitted successfully",
            "task_id": submission["task_id"],
            "processed_at": datetime.utcnow().isoformat()
        }
    
    def _task_to_dict(self, task: TaskReviewData) -> Dict[str, Any]:
        """Convert to complete task data with all detailed information (for detail view)"""
        return {
            "task_id": task.task_id,
            "instance_id": task.instance_id,
            "created_at": task.created_at,
            "file_info": task.file_info,
            "pdf_data": task.pdf_data,
            "pages_data": [
                {
                    "page_number": page.page_number,
                    "TO": page.TO,
                    "OB": page.OB,
                    "Items": page.Items
                } for page in task.pages_data
            ],
            "total_pages": task.total_pages,
            "review_reason": task.review_reason,
            "current_operation_index": task.current_operation_index
        }
    
    def _generate_mock_data(self) -> List[TaskReviewData]:
        """Generate mock picking order data"""
        import base64
        
        # Generate a minimal but valid PDF document
        pdf_content = """%PDF-1.4
1 0 obj
<<
/Type /Catalog
/Pages 2 0 R
>>
endobj

2 0 obj
<<
/Type /Pages
/Kids [3 0 R 4 0 R 5 0 R]
/Count 3
>>
endobj

3 0 obj
<<
/Type /Page
/Parent 2 0 R
/MediaBox [0 0 612 792]
/Contents 6 0 R
>>
endobj

4 0 obj
<<
/Type /Page
/Parent 2 0 R
/MediaBox [0 0 612 792]
/Contents 7 0 R
>>
endobj

5 0 obj
<<
/Type /Page
/Parent 2 0 R
/MediaBox [0 0 612 792]
/Contents 8 0 R
>>
endobj

6 0 obj
<<
/Length 44
>>
stream
BT
/F1 12 Tf
72 720 Td
(Page 1 Content) Tj
ET
endstream
endobj

7 0 obj
<<
/Length 44
>>
stream
BT
/F1 12 Tf
72 720 Td
(Page 2 Content) Tj
ET
endstream
endobj

8 0 obj
<<
/Length 44
>>
stream
BT
/F1 12 Tf
72 720 Td
(Page 3 Content) Tj
ET
endstream
endobj

xref
0 9
0000000000 65535 f 
0000000009 00000 n 
0000000058 00000 n 
0000000130 00000 n 
0000000225 00000 n 
0000000320 00000 n 
0000000415 00000 n 
0000000509 00000 n 
0000000603 00000 n 
trailer
<<
/Size 9
/Root 1 0 R
>>
startxref
697
%%EOF"""
        # Read 1.pdf as mocked data and encode it as base64 for mock API
        # English comment: Read the local file 1.pdf and encode it as base64 to simulate PDF data in mock mode
        import base64
        import os

        pdf_path =  "1.pdf"
        if os.path.exists(pdf_path):
            with open(pdf_path, "rb") as f:
                pdf_content = f.read()
            mock_pdf_base64 = base64.b64encode(pdf_content).decode()
        else:
            # If 1.pdf does not exist, use a simple placeholder PDF string
            pdf_content = """%PDF-1.4
1 0 obj
<< /Type /Catalog /Pages 2 0 R >>
endobj
2 0 obj
<< /Type /Pages /Kids [3 0 R] /Count 1 >>
endobj
3 0 obj
<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R >>
endobj
4 0 obj
<< /Length 44 >>
stream
BT
/F1 24 Tf
100 700 Td
(Mock PDF) Tj
ET
endstream
endobj
xref
0 5
0000000000 65535 f 
0000000010 00000 n 
0000000061 00000 n 
0000000112 00000 n 
0000000211 00000 n 
trailer
<< /Size 5 /Root 1 0 R >>
startxref
300
%%EOF"""
            mock_pdf_base64 = base64.b64encode(pdf_content.encode('latin1')).decode()
        
        
        # Generate data for different pages
        mock_pages_data = [
            # Task 1 - 3 pages of data
            [
                {
                    "page_number": 1,
                    "TO": "5001012345",
                    "OB": "8000456789",
                    "Items": [
                        {"Line_no": 1, "Item": "CHKN123", "UOM": "LB", "Ordered": 20.0, "Picked": 18.4, "Selection": [18.4, 18.4], "Marked": False},
                        {"Line_no": 2, "Item": "CVEG45", "UOM": "CV", "Ordered": 3, "Picked": 2, "Selection": [], "Marked": True}
                    ]
                },
                {
                    "page_number": 2,
                    "TO": "5001012345",
                    "OB": "8000456789",
                    "Items": [
                        {"Line_no": 1, "Item": "BEEF456", "UOM": "LB", "Ordered": 15.5, "Picked": 15.5, "Selection": [15.5, 15.5], "Marked": False},
                        {"Line_no": 2, "Item": "PORK789", "UOM": "LB", "Ordered": 12.0, "Picked": 11.8, "Selection": [12.0, 11.8], "Marked": True}
                    ]
                },
                {
                    "page_number": 3,
                    "TO": "5001012345",
                    "OB": "8000456789",
                    "Items": [
                        {"Line_no": 1, "Item": "FISH101", "UOM": "LB", "Ordered": 8.0, "Picked": 7.9, "Selection": [8.0, 7.9], "Marked": True},
                        {"Line_no": 2, "Item": "LAMB202", "UOM": "LB", "Ordered": 6.5, "Picked": 6.5, "Selection": [6.5, 6.5], "Marked": False}
                    ]
                }
            ],
            # Task 2 - 2 pages of data
            [
                {
                    "page_number": 1,
                    "TO": "5001012346",
                    "OB": "8000456790",
                    "Items": [
                        {"Line_no": 1, "Item": "RICE303", "UOM": "BG", "Ordered": 50, "Picked": 48, "Selection": [50, 48], "Marked": True},
                        {"Line_no": 2, "Item": "FLOUR404", "UOM": "BG", "Ordered": 25, "Picked": 25, "Selection": [25, 25], "Marked": False}
                    ]
                },
                {
                    "page_number": 2,
                    "TO": "5001012346",
                    "OB": "8000456790",
                    "Items": [
                        {"Line_no": 1, "Item": "SUGAR505", "UOM": "BG", "Ordered": 30, "Picked": 29, "Selection": [30, 29], "Marked": True},
                        {"Line_no": 2, "Item": "SALT606", "UOM": "BG", "Ordered": 40, "Picked": 40, "Selection": [40, 40], "Marked": False}
                    ]
                }
            ]
        ]
        
        review_reasons = [
            "OCR cannot accurately recognize TO number",
            "Low confidence in recognizing material code CVEG45"
        ]
        
        tasks = []
        for i, pages_data in enumerate(mock_pages_data):
            # Create PageData object list
            page_objects = []
            for page_data in pages_data:
                page_objects.append(PageData(
                    page_number=page_data["page_number"],
                    TO=page_data["TO"],
                    OB=page_data["OB"],
                    Items=page_data["Items"]
                ))
            
            task = TaskReviewData(
                task_id=f"task_{i+1:03d}",
                instance_id=f"flow-file-20241201120{i:03d}-{random.randint(1000,9999):04x}",
                created_at=datetime.utcnow().isoformat(),
                file_info={
                    "filename": f"picking_order_{i+1:03d}.pdf",
                    "file_path": f"/storage/tickets/picking_order_{i+1:03d}.pdf"
                },
                pdf_data=mock_pdf_base64,
                pages_data=page_objects,
                total_pages=len(pages_data),
                review_reason=review_reasons[i % len(review_reasons)],
                current_operation_index=2
            )
            tasks.append(task)
        
        return tasks

class DatabaseTaskReviewAPIHandler(TaskReviewAPIHandler):
    """Real database handler"""
    
    def __init__(self):
        self.collection = db_config.get_collection("workflow_tasks")
    
    async def get_human_review_tasks(self) -> List[Dict[str, Any]]:
        try:
            cursor = self.collection.find({
                "task_type": TaskType.TICKET_PRE_PROCESSING.value,
                "status": TaskStatus.PENDING.value
            }).sort("created_at", -1)
            
            tasks = []
            for doc in cursor:
                task_data = self._convert_doc_to_list_item_dict(doc)
                if task_data:
                    tasks.append(task_data)
            
            return tasks
        except Exception as e:
            logger.error(f"Error fetching human review tasks: {e}")
            return []
    
    async def get_reviewed_tasks(self) -> List[Dict[str, Any]]:
        try:
            cursor = self.collection.find({
                "task_type": TaskType.TICKET_PRE_PROCESSING.value,
                "status": TaskStatus.CLOSED.value
            }).sort("updated_at", -1)
            
            tasks = []
            for doc in cursor:
                task_data = self._convert_reviewed_doc_to_dict(doc)
                if task_data:
                    tasks.append(task_data)
            
            return tasks
        except Exception as e:
            logger.error(f"Error fetching reviewed tasks: {e}")
            return []
    
    async def get_draft_tasks(self) -> List[Dict[str, Any]]:
        try:
            # Query for all tasks that have a "draft" field
            cursor = self.collection.find({
                "task_type": TaskType.TICKET_PRE_PROCESSING.value,
                "draft": {"$exists": True}
            }).sort("draft.saved_at", -1)  # Sort by draft save time, newest first
            
            tasks = []
            for doc in cursor:
                task_data = self._convert_doc_to_list_item_dict(doc)
                if task_data:
                    tasks.append(task_data)
            
            return tasks
        except Exception as e:
            logger.error(f"Error fetching draft tasks: {e}")
            return []
    
    def _convert_doc_to_list_item_dict(self, doc: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Convert database document to lightweight list item dictionary"""
        try:
            # Get raw data
            rawdata = doc.get("rawdata", {})
            pdf_path = rawdata.get("pdf_path", "")
            extracted_data = rawdata.get("extracted_data", [])
            
            # Check if there's a saved draft
            draft = doc.get("draft", {})
            has_draft = bool(draft)
            draft_saved_at = draft.get("saved_at", "") if has_draft else ""
            
            # Build file information
            filename = os.path.basename(pdf_path) if pdf_path else "unknown.pdf"
            file_info = {
                "filename": filename,
                "file_path": pdf_path
            }
            
            # Calculate summary statistics
            total_pages = 0
            all_items = []
            to_numbers = set()
            ob_numbers = set()
            
            # extracted_data is page array
            if isinstance(extracted_data, list):
                total_pages = len(extracted_data)
                
                for page_info in extracted_data:
                    # Get TO and OB
                    if page_info.get("TO", {}).get("value"):
                        to_numbers.add(page_info["TO"]["value"])
                    if page_info.get("OB", {}).get("value"):
                        ob_numbers.add(page_info["OB"]["value"])
                    
                    # Count material items
                    items = page_info.get("Items", [])
                    all_items.extend(items)
            
            return {
                "task_id": str(doc["_id"]),
                "instance_id": doc.get("id", str(doc["_id"])),
                "created_at": doc.get("created_at", datetime.utcnow()).isoformat(),
                "file_info": file_info,
                "summary": {
                    "total_pages": total_pages,
                    # INSERT_YOUR_CODE
                    # Convert the set of TO numbers to a string representation
                    "to_number": ",".join([str(x) for x in list(to_numbers)]) if to_numbers else "",
                    # INSERT_YOUR_CODE
                    # Convert the set of OB numbers to a string representation
                    "ob_number": ",".join([str(x) for x in list(ob_numbers)]) if ob_numbers else "",
                    "items_count": len(all_items)
                },
                "review_reason": extracted_data[0].get("review_reason", "Needs human review") if extracted_data else "Needs human review",
                "has_draft": has_draft,
                "draft_saved_at": draft_saved_at
            }
        except Exception as e:
            logger.error(f"Error converting doc to list item: {e}")
            return None
    
    def _convert_reviewed_doc_to_dict(self, doc: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Convert reviewed database document to list item dictionary"""
        try:
            # Get raw data and reviewed data
            rawdata = doc.get("rawdata", {})
            fixed_data = doc.get("fixed_data", {})
            pdf_path = rawdata.get("pdf_path", "")
            corrected_pages_data = fixed_data.get("corrected_pages_data", [])
            
            # Build file information
            filename = os.path.basename(pdf_path) if pdf_path else "unknown.pdf"
            file_info = {
                "filename": filename,
                "file_path": pdf_path
            }
            
            # Calculate summary statistics (from reviewed data)
            total_pages = 0
            all_items = []
            to_numbers = set()
            ob_numbers = set()
            
            if isinstance(corrected_pages_data, list):
                total_pages = len(corrected_pages_data)
                
                for page_info in corrected_pages_data:
                    # Get TO and OB
                    if page_info.get("TO"):
                        to_numbers.add(page_info["TO"])
                    if page_info.get("OB"):
                        ob_numbers.add(page_info["OB"])
                    
                    # Count material items
                    items = page_info.get("Items", [])
                    all_items.extend(items)
            
            # Get review information
            action = fixed_data.get("action", "unknown")
            reviewed_at = fixed_data.get("reviewed_at", "")
            comments = fixed_data.get("comments", "")
            excel_file = fixed_data.get("excel_file", "")
            
            # Debug logging
            task_id = str(doc["_id"])
            logger.info(f"Converting reviewed task {task_id}: has fixed_data={bool(fixed_data)}, excel_file='{excel_file}'")
            if fixed_data:
                logger.info(f"Task {task_id} fixed_data keys: {list(fixed_data.keys())}")
            
            return {
                "task_id": task_id,
                "instance_id": doc.get("id", str(doc["_id"])),
                "created_at": doc.get("created_at", datetime.utcnow()).isoformat(),
                "reviewed_at": reviewed_at,
                "file_info": file_info,
                "summary": {
                    "total_pages": total_pages,
                    "to_number": ",".join([str(x) for x in list(to_numbers)]) if to_numbers else "",
                    "ob_number": ",".join([str(x) for x in list(ob_numbers)]) if ob_numbers else "",
                    "items_count": len(all_items)
                },
                "action": action,
                "comments": comments,
                "excel_file": excel_file
            }
        except Exception as e:
            logger.error(f"Error converting reviewed doc to dict: {e}")
            return None
    
    async def get_task_detail(self, task_id: str) -> Optional[Dict[str, Any]]:
        try:
            doc = self.collection.find_one({"_id": ObjectId(task_id)})
            if doc:
                return self._convert_doc_to_dict(doc)
            return None
        except Exception as e:
            logger.error(f"Error fetching task detail for {task_id}: {e}")
            return None
    
    def _convert_doc_to_dict(self, doc: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Convert database document to complete dictionary (for detail view)"""
        try:
            # Get raw data
            rawdata = doc.get("rawdata", {})
            pdf_path = rawdata.get("pdf_path", "")
            extracted_data = rawdata.get("extracted_data", [])
            
            # Read PDF file and convert to base64
            pdf_data = ""
            if pdf_path and os.path.exists(pdf_path):
                import base64
                with open(pdf_path, "rb") as f:
                    pdf_content = f.read()
                pdf_data = base64.b64encode(pdf_content).decode()
            
            # Check if there's a saved draft
            draft = doc.get("draft", {})
            has_draft = bool(draft)
            draft_saved_at = draft.get("saved_at", "") if has_draft else ""
            
            # If draft exists, use draft data instead of original
            if has_draft:
                logger.info(f"Loading draft for task {str(doc['_id'])}, saved at {draft_saved_at}")
                draft_pages_data = draft.get("corrected_pages_data", [])
                draft_comments = draft.get("comments", "")
                
                # Use draft pages data if available and not empty
                if draft_pages_data and len(draft_pages_data) > 0:
                    logger.info(f"Using draft data with {len(draft_pages_data)} pages")
                    pages_data = draft_pages_data
                else:
                    logger.warning(f"Draft exists but has no pages data, falling back to original data")
                    pages_data = self._process_extracted_data(extracted_data)
                comments = draft_comments
            else:
                # No draft, process original extracted data
                pages_data = self._process_extracted_data(extracted_data)
                comments = ""
            
            # Build file information
            filename = os.path.basename(pdf_path) if pdf_path else "unknown.pdf"
            file_info = {
                "filename": filename,
                "file_path": pdf_path
            }
            
            return {
                "task_id": str(doc["_id"]),
                "instance_id": doc.get("id", str(doc["_id"])),
                "created_at": doc.get("created_at", datetime.utcnow()).isoformat(),
                "file_info": file_info,
                "pdf_data": pdf_data,
                "pages_data": pages_data,
                "total_pages": len(pages_data),
                "review_reason": extracted_data[0].get("review_reason", "Needs human review") if extracted_data else "Needs human review",
                "current_operation_index": doc.get("current_operation_index", 0),
                "has_draft": has_draft,
                "draft_saved_at": draft_saved_at,
                "draft_comments": comments if has_draft else ""
            }
        except Exception as e:
            logger.error(f"Error converting doc: {e}")
            return None
    
    def _process_extracted_data(self, extracted_data: List[Dict]) -> List[Dict]:
        """Process extracted_data and convert to frontend expected format"""
        pages_data = []
        if isinstance(extracted_data, list):
            for page_index, page_info in enumerate(extracted_data):
                # Get handwritten_qty2 array for UOM=CV replacement
                handwritten_qty2 = page_info.get("handwritten_qty2", [])
                picked_overrides = page_info.get("picked_overrides",[])
                # Build page data
                page_data = {
                    "page_number": page_index + 1,
                    "TO": page_info.get("TO", {}).get("value", ""),
                    "OB": page_info.get("OB", {}).get("value", ""),
                    "ShipTo":page_info.get("Ship To", {}).get("value", ""),
                    "Items": []
                }
                
                # Process material items
                items = page_info.get("Items", [])
                for item_index, item in enumerate(items):
                    # Extract basic information
                    selection=[]
                    item_code = item.get("Item", {}).get("value", "")
                    qty_order = item.get("Qty Order", {}).get("value", 0)
                    line_no= item.get("Line#", {}).get("value", 0)
                    uom = item.get("UOM", {}).get("value", "")
                    picked_value = item.get("Picked", {}).get("value")
                    
                    # Safe conversion functions
                    def safe_to_float(value, default=0.0):
                        """Safely convert value to float"""
                        if value is None:
                            return default
                        if isinstance(value, (int, float)):
                            return float(value)
                        if isinstance(value, str):
                            try:
                                # Remove commas and try to convert
                                return float(value.replace(",", ""))
                            except (ValueError, AttributeError):
                                logger.warning(f"Cannot convert '{value}' to float, using default {default}")
                                return default
                        return default
                    
                    def safe_to_int(value, default=0):
                        """Safely convert value to integer"""
                        if value is None:
                            return default
                        if isinstance(value, int):
                            return value
                        if isinstance(value, float):
                            return int(value)
                        if isinstance(value, str):
                            try:
                                # Try converting to float first, then to integer
                                return int(float(value.replace(",", "")))
                            except (ValueError, AttributeError):
                                # If contains hyphens or other non-numeric characters, try extracting first number
                                import re
                                match = re.search(r'\d+', value)
                                if match:
                                    return int(match.group())
                                logger.warning(f"Cannot convert '{value}' to int, using default {default}")
                                return default
                        return default
                    
                    # Use safe conversion functions
                    picked_value = safe_to_float(picked_value, 0.0)
                    selection.append(picked_value)
                    # Special handling: When UOM=CV, use handwritten_qty2 value to replace Picked value
                    if uom == "CV" and item_index < len(handwritten_qty2):
                        handwritten_data = handwritten_qty2[item_index]
                        if handwritten_data.get("value") is not None:
                            picked_value = safe_to_float(handwritten_data["value"], 0.0)
                    elif uom =="LB" and item_index < len(picked_overrides):
                        picked_overrides_data = picked_overrides[item_index]
                        if picked_overrides_data.get("value") is not None:
                            picked_value = safe_to_float(picked_overrides_data["value"], 0.0)
                            selection.append(picked_value)
                    # Determine if this item should be marked for attention
                    marked = False
                    if uom == "CV":
                        marked = True
                    elif len(selection) == 2:
                        # Check if selection has exactly two identical values
                        if selection[0] != selection[1]:
                            marked = True
                    else:
                        # Selection doesn't have exactly 2 values
                        marked = True
                    
                    item_data = {
                        "Line_no": safe_to_int(line_no, 0),
                        "Item": item_code,
                        "UOM": uom,
                        "Ordered": safe_to_float(qty_order, 0.0),
                        "Picked": safe_to_float(picked_value, 0.0),
                        "Selection": selection,
                        "Marked": marked
                    }
                    page_data["Items"].append(item_data)
                
                pages_data.append(page_data)
        
        return pages_data

    async def submit_review(self, submission: Dict[str, Any]) -> Dict[str, Any]:
        """Submit review results"""
        try:
            task_id = submission["task_id"]
            corrected_pages_data = submission["corrected_pages_data"]
            action = submission["action"]
            comments = submission.get("comments", "")
            # Use pandas to generate Excel file, each section includes header information, header needs to be inserted before each item line, and create a new excel file
            import pandas as pd
            import os
            final_rows=[]
            for page in corrected_pages_data:
                # Extract page header information as base data
                page_header_info = {
                    "Page Number": page.get("page_number", ""),
                    "TO": page.get("TO", ""),
                    "OB": page.get("OB", ""),
                    "Ship To": page.get("ShipTo", "")
                }

                # Iterate through all product details on the current page
                for item in page.get("Items", []): # Use .get() to ensure no error when Items key doesn't exist
                    # Create a new row dictionary, first copy page header information
                    row_data = page_header_info.copy()

                    # Then add current product detail information to the same row
                    row_data["Item"] = item.get("Item", "")
                    row_data["UOM"] = item.get("UOM", "")
                    row_data["Ordered"] = item.get("Ordered", "")
                    row_data["Picked"] = item.get("Picked", "")

                    # Add complete row data to the list
                    final_rows.append(row_data)

            # Use pandas DataFrame to create and save Excel
            df = pd.DataFrame(final_rows)
            
            # Generate filename in format YYYYMMDD_TaskID_vX.xlsx
            from datetime import datetime
            from pathlib import Path
            
            today_str = datetime.now().strftime("%Y%m%d")
            base_filename = f"{today_str}_{task_id}"
            
            # Define output directory
            output_dir = Path(r"D:\File\AI\TAWA\data\inbox\Input")
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # Find next version number
            version = 1
            while True:
                excel_filename = f"{base_filename}_v{version}.xlsx"
                excel_filepath = output_dir / excel_filename
                if not excel_filepath.exists():
                    break
                version += 1
            
            # Save Excel file
            df.to_excel(str(excel_filepath), index=False, sheet_name="ReviewData")
            logger.info(f"Excel file generated for review submission: {excel_filepath}")
            
            # Build fixed_data
            fixed_data = {
                "corrected_pages_data": corrected_pages_data,
                "action": action,
                "comments": comments,
                "reviewed_at": datetime.utcnow().isoformat(),
                "total_pages": len(corrected_pages_data),
                "excel_file": str(excel_filepath)
            }
            
            logger.info(f"Saving task {task_id} with excel_file: {fixed_data['excel_file']}")
            
            # Update database
            update_result = self.collection.update_one(
                {"_id": ObjectId(task_id)},
                {
                    "$set": {
                        "fixed_data": fixed_data,
                        "status": TaskStatus.CLOSED.value,
                        "updated_at": datetime.utcnow()
                    },
                    "$unset": {
                        "draft": ""  # Clear draft when task is submitted
                    }
                }
            )
            
            logger.info(f"Database update result: matched={update_result.matched_count}, modified={update_result.modified_count}")
            
            if update_result.modified_count > 0:
                logger.info(f"Task {task_id} review submitted successfully")
                return {
                    "success": True,
                    "message": f"Review submitted successfully. Excel file saved: {excel_filename}",
                    "task_id": task_id,
                    "excel_file": str(excel_filepath),
                    "processed_at": datetime.utcnow().isoformat()
                }
            else:
                logger.warning(f"Task {task_id} not found or not updated")
                return {
                    "success": False,
                    "message": "Task not found or update failed",
                    "task_id": task_id
                }
                
        except Exception as e:
            logger.error(f"Error submitting review for task {submission.get('task_id', 'unknown')}: {e}")
            return {
                "success": False,
                "message": f"Error submitting review: {str(e)}",
                "task_id": submission.get("task_id", "unknown")
            }
    
    async def save_draft(self, draft: Dict[str, Any]) -> Dict[str, Any]:
        """Save review draft"""
        try:
            task_id = draft["task_id"]
            corrected_pages_data = draft.get("corrected_pages_data", [])
            comments = draft.get("comments", "")
            
            # Check current task status
            task_doc = self.collection.find_one({"_id": ObjectId(task_id)})
            if not task_doc:
                logger.warning(f"Task {task_id} not found")
                return {
                    "success": False,
                    "message": "Task not found",
                    "task_id": task_id
                }
            
            current_status = task_doc.get("status")
            is_closed = current_status == TaskStatus.CLOSED.value
            
            # Build draft_data - use local time instead of UTC time
            draft_data = {
                "corrected_pages_data": corrected_pages_data,
                "comments": comments,
                "saved_at": datetime.now().isoformat()
            }
            
            # If task is CLOSED, reopen it and clear fixed_data
            if is_closed:
                logger.info(f"Reopening CLOSED task {task_id} because draft is being saved")
                update_operations = {
                    "$set": {
                        "draft": draft_data,
                        "status": TaskStatus.PENDING.value,  # Reopen task
                        "updated_at": datetime.utcnow()
                    },
                    "$unset": {
                        "fixed_data": ""  # Clear the approval/rejection data
                    }
                }
            else:
                # Task is already PENDING, just save draft
                update_operations = {
                    "$set": {
                        "draft": draft_data,
                        "updated_at": datetime.utcnow()
                    }
                }
            
            # Update database
            update_result = self.collection.update_one(
                {"_id": ObjectId(task_id)},
                update_operations
            )
            
            if update_result.modified_count > 0 or update_result.matched_count > 0:
                status_msg = " and reopened for review" if is_closed else ""
                logger.info(f"Draft saved for task {task_id}{status_msg}")
                return {
                    "success": True,
                    "message": f"Draft saved successfully{status_msg}",
                    "task_id": task_id,
                    "saved_at": draft_data["saved_at"],
                    "was_reopened": is_closed
                }
            else:
                logger.warning(f"Task {task_id} not updated")
                return {
                    "success": False,
                    "message": "Task not updated",
                    "task_id": task_id
                }
                
        except Exception as e:
            logger.error(f"Error saving draft for task {draft.get('task_id', 'unknown')}: {e}")
            return {
                "success": False,
                "message": f"Error saving draft: {str(e)}",
                "task_id": draft.get("task_id", "unknown")
            }

class TaskReviewAPIFactory:
    """API handler factory class"""
    
    @staticmethod
    def create_handler(mode: APIMode) -> TaskReviewAPIHandler:
        if mode == APIMode.MOCK:
            return MockTaskReviewAPIHandler()
        elif mode == APIMode.DATABASE:
            return DatabaseTaskReviewAPIHandler()
        else:
            raise ValueError(f"Unsupported API mode: {mode}") 