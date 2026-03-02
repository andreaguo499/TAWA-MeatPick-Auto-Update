"""Check specific task status"""
import pymongo

# Connect directly to MongoDB
client = pymongo.MongoClient("mongodb://localhost:27017/")
db = client["tawa_workflow_system"]
collection = db["workflow_tasks"]

# Check the specific task from the API response
task_id = "68f008643c4fcb441ddb851f"
from bson import ObjectId

task = collection.find_one({"_id": ObjectId(task_id)})

if task:
    print(f"Task ID: {task_id}")
    print(f"Status: '{task.get('status')}'")
    print(f"Has fixed_data: {'fixed_data' in task}")
    
    if 'fixed_data' in task:
        fixed_data = task.get('fixed_data', {})
        print(f"Action: {fixed_data.get('action')}")
        print(f"Has corrected_pages_data: {'corrected_pages_data' in fixed_data}")
        
        if 'corrected_pages_data' in fixed_data:
            pages = fixed_data.get('corrected_pages_data', [])
            print(f"Number of corrected pages: {len(pages)}")
            if pages and pages[0].get('Items'):
                first_item = pages[0]['Items'][0]
                print(f"First corrected item: {first_item.get('Item')} - Picked={first_item.get('Picked')}")
else:
    print(f"Task {task_id} not found")

client.close()
