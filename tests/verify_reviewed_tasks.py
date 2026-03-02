"""Quick script to verify reviewed tasks have corrected data saved"""
from config.database import db_config
from bson import ObjectId
from models.type import TaskStatus
import json

collection = db_config.get_collection('workflow_tasks')

# Find a closed task using the correct enum value
doc = collection.find_one({'status': TaskStatus.CLOSED.value})

if doc:
    task_id = str(doc.get('_id'))
    print(f"✓ Found closed task: {task_id}")
    
    # Check if it has fixed_data
    has_fixed_data = 'fixed_data' in doc
    print(f"✓ Has fixed_data: {has_fixed_data}")
    
    if has_fixed_data:
        fixed_data = doc.get('fixed_data', {})
        print(f"✓ Fixed data keys: {list(fixed_data.keys())}")
        print(f"✓ Action: {fixed_data.get('action')}")
        print(f"✓ Reviewed at: {fixed_data.get('reviewed_at')}")
        print(f"✓ Has corrected_pages_data: {'corrected_pages_data' in fixed_data}")
        
        if 'corrected_pages_data' in fixed_data:
            pages = fixed_data.get('corrected_pages_data', [])
            print(f"✓ Number of pages in corrected data: {len(pages)}")
            if pages:
                print(f"✓ First page sample: TO={pages[0].get('TO')}, OB={pages[0].get('OB')}")
                if pages[0].get('Items'):
                    first_item = pages[0]['Items'][0]
                    print(f"✓ First item sample: {first_item.get('Item')} - Picked={first_item.get('Picked')}")
        else:
            print("✗ ERROR: No corrected_pages_data found!")
    else:
        print("✗ ERROR: No fixed_data found in closed task!")
else:
    print("✗ No closed tasks found in database")
    print("  (This is normal if you haven't approved any tasks yet)")
    
    # Let's check what statuses actually exist
    print("\n=== Checking what statuses exist ===")
    statuses = collection.distinct('status')
    print(f"Available statuses: {statuses}")
    
    # Check if there are tasks with fixed_data but wrong status
    tasks_with_fixed_data = collection.count_documents({'fixed_data': {'$exists': True}})
    print(f"Tasks with fixed_data: {tasks_with_fixed_data}")

