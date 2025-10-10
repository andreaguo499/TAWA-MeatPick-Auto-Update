#!/usr/bin/env python3
"""
Test script for the three orchestrator functions
Demonstrates how to use loop1_confirm.py, loop2_adjust_dn.py, and loop3_create_confirm_to.py
"""

import pandas as pd
from pathlib import Path
import sys

# Add the project root to the Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from orchestrators.loop1_confirm import run_loop1_confirm
from orchestrators.loop2_adjust_dn import run_loop2_adjust_dn
from orchestrators.loop3_create_confirm_to import run_loop3_create_confirm_to


def create_sample_dataframe():
    """Create a sample dataframe for testing"""
    data = {
        'to_number': ['2611950', '2611951', '2611952'],
        'to_item': ['10', '20', '30'],
        'ob_number': ['8000001234', '8000001235', '8000001236'],
        'order_qty': [100.0, 50.0, 75.0],
        'picked_qty': [100.0, 30.0, 100.0],  # First: equal, Second: less, Third: more
        'uom': ['EA', 'EA', 'EA'],
        'site': ['SC1', 'SC1', 'SC1'],
        'material': ['MAT001', 'MAT002', 'MAT003']
    }
    return pd.DataFrame(data)


def test_loop1():
    """Test loop1_confirm"""
    print("=" * 80)
    print("Testing Loop1: LT11 逐行确认")
    print("=" * 80)
    
    df = create_sample_dataframe()
    summary = run_loop1_confirm(dataframe=df)
    
    print(f"\nLoop1 Summary:")
    print(f"  Total: {summary['total']}")
    print(f"  Success: {summary['success']}")
    print(f"  Failed: {summary['failed']}")
    print(f"  Skipped: {summary['skipped']}")
    print(f"  Exceptions: {summary['exceptions_by_code']}")
    
    return summary


def test_loop2():
    """Test loop2_adjust_dn"""
    print("\n" + "=" * 80)
    print("Testing Loop2: LT21→VL02N 改 DN 数量")
    print("=" * 80)
    
    # Create sample run_log data with to_recreate=true
    run_log_data = {
        'timestamp': ['2024-01-01 10:00:00', '2024-01-01 10:01:00'],
        'to': ['2611951', '2611952'],
        'item': ['20', '30'],
        'material': ['MAT002', 'MAT003'],
        'order': [50.0, 75.0],
        'picked': [30.0, 100.0],
        'action': ['CONFIRM_TORECREATE', 'CONFIRM_TORECREATE'],
        'to_recreate': [True, True],
        'code': ['TO_CONFIRMED', 'TO_CONFIRMED'],
        'severity': ['INFO', 'INFO'],
        'statusbar': ['Success', 'Success'],
        'retry_count': [0, 0],
        'duration_ms': [1000, 1200]
    }
    
    df = pd.DataFrame(run_log_data)
    summary = run_loop2_adjust_dn(dataframe=df)
    
    print(f"\nLoop2 Summary:")
    print(f"  Total: {summary['total']}")
    print(f"  Success: {summary['success']}")
    print(f"  Failed: {summary['failed']}")
    print(f"  Skipped: {summary['skipped']}")
    print(f"  Exceptions: {summary['exceptions_by_code']}")
    
    return summary


def test_loop3():
    """Test loop3_create_confirm_to"""
    print("\n" + "=" * 80)
    print("Testing Loop3: LT03→LT23→LT11 批确认")
    print("=" * 80)
    
    # Create sample run_log data with to_recreate=true and ob_number
    run_log_data = {
        'timestamp': ['2024-01-01 10:00:00', '2024-01-01 10:01:00'],
        'to': ['2611951', '2611952'],
        'item': ['20', '30'],
        'ob_number': ['8000001235', '8000001236'],
        'material': ['MAT002', 'MAT003'],
        'order': [50.0, 75.0],
        'picked': [30.0, 100.0],
        'action': ['CONFIRM_TORECREATE', 'CONFIRM_TORECREATE'],
        'to_recreate': [True, True],
        'code': ['TO_CONFIRMED', 'TO_CONFIRMED'],
        'severity': ['INFO', 'INFO'],
        'statusbar': ['Success', 'Success'],
        'retry_count': [0, 0],
        'duration_ms': [1000, 1200]
    }
    
    df = pd.DataFrame(run_log_data)
    summary = run_loop3_create_confirm_to(dataframe=df)
    
    print(f"\nLoop3 Summary:")
    print(f"  Total: {summary['total']}")
    print(f"  Success: {summary['success']}")
    print(f"  Failed: {summary['failed']}")
    print(f"  Skipped: {summary['skipped']}")
    print(f"  Exceptions: {summary['exceptions_by_code']}")
    
    return summary


def main():
    """Run all tests"""
    print("Starting orchestrator tests...")
    print("Note: These tests will run in dry-run mode by default")
    
    try:
        # Test each loop
        loop1_summary = test_loop1()
        loop2_summary = test_loop2()
        loop3_summary = test_loop3()
        
        # Overall summary
        print("\n" + "=" * 80)
        print("OVERALL SUMMARY")
        print("=" * 80)
        print(f"Loop1 (Confirm): {loop1_summary['success']}/{loop1_summary['total']} successful")
        print(f"Loop2 (Adjust DN): {loop2_summary['success']}/{loop2_summary['total']} successful")
        print(f"Loop3 (Create Confirm TO): {loop3_summary['success']}/{loop3_summary['total']} successful")
        
        total_success = loop1_summary['success'] + loop2_summary['success'] + loop3_summary['success']
        total_items = loop1_summary['total'] + loop2_summary['total'] + loop3_summary['total']
        
        print(f"\nOverall: {total_success}/{total_items} operations successful")
        
    except Exception as e:
        print(f"Test failed with error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
