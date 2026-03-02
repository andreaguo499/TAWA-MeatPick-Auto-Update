"""Simple debug script to check database without imports"""
import pymongo
import os
from datetime import datetime

# Connect directly to MongoDB
client = pymongo.MongoClient("mongodb://localhost:27017/")
db = client["tawa_workflow_system"]
collection = db["workflow_tasks"]

print("=== Checking task statuses ===")
# Get all unique statuses
statuses = collection.distinct('status')
print(f"All statuses in database: {statuses}")

print("\n=== Checking tasks with fixed_data ===")
# Count tasks with fixed_data
tasks_with_fixed_data = collection.count_documents({'fixed_data': {'$exists': True}})
print(f"Tasks with fixed_data: {tasks_with_fixed_data}")

print("\n=== Sample task with fixed_data ===")
# Get one task with fixed_data
sample_task = collection.find_one({'fixed_data': {'$exists': True}})
if sample_task:
    task_id = str(sample_task.get('_id'))
    status = sample_task.get('status', 'NO_STATUS')
    action = sample_task.get('fixed_data', {}).get('action', 'NO_ACTION')
    has_corrected_data = 'corrected_pages_data' in sample_task.get('fixed_data', {})
    
    print(f"Task ID: {task_id[:8]}...")
    print(f"Status: {status}")
    print(f"Action: {action}")
    print(f"Has corrected_pages_data: {has_corrected_data}")
    
    if has_corrected_data:
        corrected_pages = sample_task.get('fixed_data', {}).get('corrected_pages_data', [])
        print(f"Number of corrected pages: {len(corrected_pages)}")
        if corrected_pages and corrected_pages[0].get('Items'):
            first_item = corrected_pages[0]['Items'][0]
            print(f"First item sample: {first_item.get('Item')} - Picked={first_item.get('Picked')}")
else:
    print("No tasks with fixed_data found")

print("\n=== Checking CLOSED vs closed ===")
closed_upper = collection.count_documents({'status': 'CLOSED'})
closed_lower = collection.count_documents({'status': 'closed'})
print(f"Tasks with status 'CLOSED': {closed_upper}")
print(f"Tasks with status 'closed': {closed_lower}")

client.close()
