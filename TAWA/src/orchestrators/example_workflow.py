#!/usr/bin/env python3
"""
Example script showing how to run the three orchestrators in sequence
This demonstrates the complete workflow from initial confirmation to final batch confirmation
"""

import pandas as pd
from pathlib import Path
import sys
import json

# Add the project root to the Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from orchestrators.loop1_confirm import run_loop1_confirm
from orchestrators.loop2_adjust_dn import run_loop2_adjust_dn
from orchestrators.loop3_create_confirm_to import run_loop3_create_confirm_to


def create_sample_data():
    """Create sample data that demonstrates all three decision branches"""
    data = {
        'to_number': ['2611950', '2611951', '2611952', '2611953'],
        'to_item': ['10', '20', '30', '40'],
        'ob_number': ['8000001234', '8000001235', '8000001236', '8000001237'],
        'order_qty': [100.0, 50.0, 75.0, 200.0],
        'picked_qty': [100.0, 30.0, 100.0, 0.0],  # Equal, Less, More, Zero
        'uom': ['EA', 'EA', 'EA', 'EA'],
        'site': ['SC1', 'SC1', 'SC1', 'SC1'],
        'material': ['MAT001', 'MAT002', 'MAT003', 'MAT004']
    }
    return pd.DataFrame(data)


def run_complete_workflow():
    """Run the complete workflow: Loop1 → Loop2 → Loop3"""
    
    print("=" * 80)
    print("COMPLETE WORKFLOW: Loop1 → Loop2 → Loop3")
    print("=" * 80)
    
    # Create sample data
    df = create_sample_data()
    print(f"Created sample data with {len(df)} rows")
    print("Data preview:")
    print(df[['to_number', 'to_item', 'order_qty', 'picked_qty']].to_string())
    
    # Step 1: Loop1 - Initial confirmation
    print("\n" + "=" * 60)
    print("STEP 1: Loop1 - Initial TO Confirmation")
    print("=" * 60)
    
    loop1_summary = run_loop1_confirm(dataframe=df)
    print(f"Loop1 Results: {loop1_summary['success']}/{loop1_summary['total']} successful")
    
    # Step 2: Loop2 - Adjust DN quantities
    print("\n" + "=" * 60)
    print("STEP 2: Loop2 - Adjust DN Quantities")
    print("=" * 60)
    
    loop2_summary = run_loop2_adjust_dn()
    print(f"Loop2 Results: {loop2_summary['success']}/{loop2_summary['total']} successful")
    
    # Step 3: Loop3 - Create and confirm new TOs
    print("\n" + "=" * 60)
    print("STEP 3: Loop3 - Create and Confirm New TOs")
    print("=" * 60)
    
    loop3_summary = run_loop3_create_confirm_to()
    print(f"Loop3 Results: {loop3_summary['success']}/{loop3_summary['total']} successful")
    
    # Final summary
    print("\n" + "=" * 80)
    print("FINAL SUMMARY")
    print("=" * 80)
    
    total_operations = loop1_summary['total'] + loop2_summary['total'] + loop3_summary['total']
    total_successful = loop1_summary['success'] + loop2_summary['success'] + loop3_summary['success']
    total_failed = loop1_summary['failed'] + loop2_summary['failed'] + loop3_summary['failed']
    total_skipped = loop1_summary['skipped'] + loop2_summary['skipped'] + loop3_summary['skipped']
    
    print(f"Loop1 (Initial Confirmation): {loop1_summary['success']}/{loop1_summary['total']} successful")
    print(f"Loop2 (DN Adjustment): {loop2_summary['success']}/{loop2_summary['total']} successful")
    print(f"Loop3 (Batch Confirmation): {loop3_summary['success']}/{loop3_summary['total']} successful")
    print(f"\nOverall: {total_successful}/{total_operations} operations successful")
    print(f"Failed: {total_failed}, Skipped: {total_skipped}")
    
    # Show exceptions
    all_exceptions = {}
    for summary in [loop1_summary, loop2_summary, loop3_summary]:
        for code, count in summary['exceptions_by_code'].items():
            all_exceptions[code] = all_exceptions.get(code, 0) + count
    
    if all_exceptions:
        print(f"\nExceptions by code: {all_exceptions}")
    
    # Show checkpoint status
    checkpoint_file = Path("state/checkpoints.json")
    if checkpoint_file.exists():
        with open(checkpoint_file, 'r', encoding='utf-8') as f:
            checkpoints = json.load(f)
        print(f"\nCheckpoints created: {len(checkpoints)}")
        print("Checkpoint keys:", list(checkpoints.keys())[:5], "..." if len(checkpoints) > 5 else "")
    
    return {
        'loop1': loop1_summary,
        'loop2': loop2_summary,
        'loop3': loop3_summary,
        'total_operations': total_operations,
        'total_successful': total_successful,
        'total_failed': total_failed,
        'total_skipped': total_skipped,
        'all_exceptions': all_exceptions
    }


def demonstrate_idempotency():
    """Demonstrate idempotency by running the workflow twice"""
    
    print("\n" + "=" * 80)
    print("IDEMPOTENCY DEMONSTRATION")
    print("=" * 80)
    
    # First run
    print("First run:")
    first_run = run_complete_workflow()
    
    # Second run (should skip already processed items)
    print("\nSecond run (should skip already processed items):")
    second_run = run_complete_workflow()
    
    # Compare results
    print("\n" + "=" * 60)
    print("IDEMPOTENCY COMPARISON")
    print("=" * 60)
    
    print(f"First run - Total operations: {first_run['total_operations']}")
    print(f"Second run - Total operations: {second_run['total_operations']}")
    print(f"First run - Successful: {first_run['total_successful']}")
    print(f"Second run - Successful: {second_run['total_successful']}")
    print(f"First run - Skipped: {first_run['total_skipped']}")
    print(f"Second run - Skipped: {second_run['total_skipped']}")
    
    if second_run['total_skipped'] > 0:
        print("✓ Idempotency working correctly - items were skipped on second run")
    else:
        print("⚠ Idempotency may not be working - no items were skipped")


def main():
    """Main function"""
    print("Orchestrator Workflow Example")
    print("This example demonstrates the complete workflow and idempotency")
    
    try:
        # Run complete workflow
        results = run_complete_workflow()
        
        # Demonstrate idempotency
        demonstrate_idempotency()
        
        print("\n" + "=" * 80)
        print("EXAMPLE COMPLETED SUCCESSFULLY")
        print("=" * 80)
        
    except Exception as e:
        print(f"Example failed with error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
