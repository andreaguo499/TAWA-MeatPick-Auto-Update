#!/usr/bin/env python3
"""
Example: Copy TO Numbers from Excel to CSV

This example shows how to use the copy_tonumbers_to_csv function
to copy TO numbers from a SAP LT23 export file to a CSV file.
"""

import os
import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / 'src'))


def example_with_default_paths():
    """Example using default paths"""
    print("=" * 70)
    print("Example 1: Using Default Paths")
    print("=" * 70)
    
    from src.services.lt23_excel_handler import standalone_copy_tonumbers_to_csv
    
    # Use default paths
    success = standalone_copy_tonumbers_to_csv()
    
    if success:
        print("\n✓ Successfully copied TO numbers to CSV!")
    else:
        print("\n✗ Failed to copy TO numbers")
    
    return success


def example_with_custom_paths():
    """Example using custom paths"""
    print("\n" + "=" * 70)
    print("Example 2: Using Custom Paths")
    print("=" * 70)
    
    from src.services.lt23_excel_handler import copy_tonumbers_to_csv
    
    # Custom file paths
    excel_file = r"D:\File\AI\TAWA\temp\TONUMBER0339.XLSX"
    csv_file = r"D:\File\AI\TAWA\data\inbox\OCR_for_Picking_New_updated.csv"
    
    print(f"\nSource Excel: {excel_file}")
    print(f"Target CSV:   {csv_file}")
    
    # Copy TO numbers
    success = copy_tonumbers_to_csv(excel_file, csv_file)
    
    if success:
        print("\n✓ Successfully copied TO numbers to CSV!")
    else:
        print("\n✗ Failed to copy TO numbers")
    
    return success


def example_with_different_ob_number():
    """Example with different OB number"""
    print("\n" + "=" * 70)
    print("Example 3: Using Different OB Number")
    print("=" * 70)
    
    from src.services.lt23_excel_handler import copy_tonumbers_to_csv
    
    # Different OB number
    ob_number = "0339"  # Change this to your OB number
    
    excel_file = rf"D:\File\AI\TAWA\temp\TONUMBER{ob_number}.XLSX"
    csv_file = r"D:\File\AI\TAWA\data\inbox\OCR_for_Picking_New_updated.csv"
    
    print(f"\nOB Number:    {ob_number}")
    print(f"Source Excel: {excel_file}")
    print(f"Target CSV:   {csv_file}")
    
    # Check if Excel file exists
    if not os.path.exists(excel_file):
        print(f"\n✗ Excel file not found: {excel_file}")
        print("Please export TO list from SAP LT23 first.")
        return False
    
    # Copy TO numbers
    success = copy_tonumbers_to_csv(excel_file, csv_file)
    
    if success:
        print("\n✓ Successfully copied TO numbers to CSV!")
    else:
        print("\n✗ Failed to copy TO numbers")
    
    return success


def main():
    """Main function to run all examples"""
    print("\n" + "=" * 70)
    print("COPY TO NUMBERS TO CSV - EXAMPLES")
    print("=" * 70)
    print("\nThese examples demonstrate how to copy TO numbers from")
    print("a SAP LT23 export file to a CSV file for batch processing.")
    print("\n" + "=" * 70)
    
    # Example 1: Default paths
    example1_success = example_with_default_paths()
    
    # Example 2: Custom paths
    example2_success = example_with_custom_paths()
    
    # Example 3: Different OB number
    example3_success = example_with_different_ob_number()
    
    # Summary
    print("\n" + "=" * 70)
    print("EXAMPLES SUMMARY")
    print("=" * 70)
    print(f"Example 1 (Default Paths):   {'✓ PASSED' if example1_success else '✗ FAILED'}")
    print(f"Example 2 (Custom Paths):    {'✓ PASSED' if example2_success else '✗ FAILED'}")
    print(f"Example 3 (Different OB):    {'✓ PASSED' if example3_success else '✗ FAILED'}")
    print("=" * 70)


if __name__ == "__main__":
    main()




