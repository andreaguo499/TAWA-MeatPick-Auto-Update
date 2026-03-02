"""Debug script to check actual task statuses in database"""
from config.database import db_config
from bson import ObjectId
import json

collection = db_config.get_collection('workflow_tasks')

print("=== Checking all task statuses ===")
# Get all tasks and their statuses
tasks = list(collection.find({}, {'_id': 1, 'status': 1, 'fixed_data': 1}))

print(f"Total tasks in database: {len(tasks)}")

status_counts = {}
for task in tasks:
    status = task.get('status', 'NO_STATUS')
    status_counts[status] = status_counts.get(status, 0) + 1

print("\nStatus distribution:")
for status, count in status_counts.items():
    print(f"  {status}: {count} tasks")

print("\n=== Checking tasks with fixed_data ===")
tasks_with_fixed_data = list(collection.find({'fixed_data': {'$exists': True}}, {'_id': 1, 'status': 1, 'fixed_data.action': 1}))
print(f"Tasks with fixed_data: {len(tasks_with_fixed_data)}")

for task in tasks_with_fixed_data[:5]:  # Show first 5
    task_id = str(task.get('_id'))
    status = task.get('status', 'NO_STATUS')
    action = task.get('fixed_data', {}).get('action', 'NO_ACTION')
    print(f"  Task {task_id[:8]}... - Status: {status}, Action: {action}")

print("\n=== Checking what status values exist ===")
all_statuses = set()
for task in tasks:
    all_statuses.add(task.get('status', 'NO_STATUS'))

print(f"All unique status values: {sorted(all_statuses)}")

