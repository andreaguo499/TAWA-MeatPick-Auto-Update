#!/usr/bin/env python3
"""
Test script for improved VL02N functionality

This script tests the new VBA logic implementation:
1. LT21 lookup to get VBELN and POSNR
2. VL02N with robust item positioning
3. Message 150 handling for quantity limits
4. Enhanced error handling
"""

import sys
import os
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from services.vl02n_improved import process_delivery_item
from orchestrator.phase_vl02n_improved import phase_vl02n_improved_processing


def test_improved_vl02n_dry_run():
    """Test improved VL02N functionality in dry-run mode"""
    print("=" * 60)
    print("Testing Improved VL02N Functionality (Dry Run)")
    print("=" * 60)
    
    # Test data
    test_cases = [
        {
            "to_number": "2610749",
            "to_item": "001",
            "picked_qty": 25.5,
            "warehouse": "SC1",
            "description": "Normal case - should succeed"
        },
        {
            "to_number": "2610750",
            "to_item": "002", 
            "picked_qty": 30.0,
            "warehouse": "SC1",
            "description": "Message 150 case - should trigger partial success"
        },
        {
            "to_number": "2610751",
            "to_item": "003",
            "picked_qty": 15.0,
            "warehouse": "SC1",
            "description": "Small quantity - should succeed"
        }
    ]
    
    print(f"Running {len(test_cases)} test cases...\n")
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"Test Case {i}: {test_case['description']}")
        print(f"  TO: {test_case['to_number']}, Item: {test_case['to_item']}")
        print(f"  Picked Qty: {test_case['picked_qty']}, Warehouse: {test_case['warehouse']}")
        
        try:
            result = process_delivery_item(
                test_case["to_number"],
                test_case["to_item"],
                test_case["picked_qty"],
                test_case["warehouse"]
            )
            
            print(f"  Result: {'SUCCESS' if result['success'] else 'FAILED'}")
            print(f"  Code: {result['code']}")
            print(f"  Message: {result['message']}")
            
            if result.get("available") is not None:
                print(f"  Available: {result['available']}")
            if result.get("difference") is not None:
                print(f"  Difference: {result['difference']}")
                
        except Exception as e:
            print(f"  ERROR: {str(e)}")
        
        print()
    
    print("=" * 60)
    print("Test completed")


def test_phase_processing():
    """Test the phase processing functionality"""
    print("=" * 60)
    print("Testing Phase Processing (Dry Run)")
    print("=" * 60)
    
    try:
        phase_vl02n_improved_processing(dry_run_override=True)
        print("Phase processing completed successfully")
    except Exception as e:
        print(f"Phase processing failed: {str(e)}")
    
    print("=" * 60)


def main():
    """Main test function"""
    print("Improved VL02N Test Suite")
    print("This test runs in dry-run mode only")
    print()
    
    # Test individual functionality
    test_improved_vl02n_dry_run()
    
    # Test phase processing
    test_phase_processing()
    
    print("\nAll tests completed!")


if __name__ == "__main__":
    main()
