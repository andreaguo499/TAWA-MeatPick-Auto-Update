#!/usr/bin/env python3
"""
Test script for copying TO numbers from Excel to CSV
"""

import os
import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / 'src'))

def test_copy_tonumbers():
    """Test the copy_tonumbers_to_csv function"""
    try:
        from src.services.lt23_excel_handler import standalone_copy_tonumbers_to_csv
        
        print("Testing TO numbers copy functionality...")
        print("=" * 60)
        
        # Test with default paths
        success = standalone_copy_tonumbers_to_csv()
        
        if success:
            print("\n✓ Test completed successfully!")
            print("TO numbers have been copied from Excel to CSV")
        else:
            print("\n✗ Test failed!")
            print("Please check the file paths and ensure files exist")
            
        return success
        
    except ImportError as e:
        print(f"✗ Import error: {e}")
        print("Make sure you're running from the TAWA project root directory")
        return False
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_with_custom_paths():
    """Test with custom file paths"""
    try:
        from src.services.lt23_excel_handler import copy_tonumbers_to_csv
        
        # Custom paths
        temp_file = r"D:\File\AI\TAWA\temp\TONUMBER0339.XLSX"
        main_csv = r"D:\File\AI\TAWA\data\inbox\OCR_for_Picking_New_updated.csv"
        
        print("Testing with custom paths...")
        print(f"Source: {temp_file}")
        print(f"Target: {main_csv}")
        print("=" * 60)
        
        # Check if files exist
        if not os.path.exists(temp_file):
            print(f"✗ Source file not found: {temp_file}")
            return False
            
        if not os.path.exists(main_csv):
            print(f"✗ Target file not found: {main_csv}")
            return False
        
        success = copy_tonumbers_to_csv(temp_file, main_csv)
        
        if success:
            print("\n✓ Custom path test completed successfully!")
        else:
            print("\n✗ Custom path test failed!")
            
        return success
        
    except Exception as e:
        print(f"✗ Error in custom path test: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("TO Numbers Copy Test Script")
    print("=" * 60)
    
    # Test 1: Default paths
    print("\n1. Testing with default paths...")
    test1_success = test_copy_tonumbers()
    
    # Test 2: Custom paths
    print("\n2. Testing with custom paths...")
    test2_success = test_with_custom_paths()
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    print(f"Default paths test: {'✓ PASSED' if test1_success else '✗ FAILED'}")
    print(f"Custom paths test: {'✓ PASSED' if test2_success else '✗ FAILED'}")
    
    if test1_success or test2_success:
        print("\n✓ At least one test passed. Function is working!")
    else:
        print("\n✗ All tests failed. Please check the implementation.")



