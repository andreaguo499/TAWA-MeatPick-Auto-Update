import json
from config.database import db_config
from models.type import TicketPreprocessingTask, RawData, TaskStatus, TaskType


def create(pdf_file,json_file):
    # INSERT_YOUR_CODE
    # 读取json_file为llm_analysis
    import json
    with open(json_file, "r", encoding="utf-8") as f:
        llm_analysis = json.load(f)

 
    try:
        print(f"💾 Creating database record for PDF: {str(pdf_file)}")
        
        # Determine review reason based on analysis results
        
        # Create RawData object
        raw_data = RawData(
            pdf_path=str(pdf_file),
            extracted_data=llm_analysis
        )
        
        # Create TicketPreprocessingTask
        task = TicketPreprocessingTask(
            rawdata=raw_data,
            fixed_data={}  # Will be populated after human review
        )
        
        # Save to database
        collection = db_config.get_collection("workflow_tasks")
        task_dict = task.dict()
        
        # Convert UUID to string for MongoDB
        task_dict["id"] = str(task.id)
        task_dict["created_at"] = task.created_at
        
        # Insert into database
        insert_result = collection.insert_one(task_dict)
        task_id = str(insert_result.inserted_id)
        
        print(f"✅ Database record created with ID: {task_id}")
        print(f"📋 Task status: {TaskStatus.PENDING.value}")
        print(f"🏷️  Task type: {TaskType.TICKET_PRE_PROCESSING.value}")
                            
    except Exception as e:
        print(f"❌ Error creating database record: {e}")


