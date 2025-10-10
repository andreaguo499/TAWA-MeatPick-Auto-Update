#!/usr/bin/env python3
"""
SAP Standalone Script Python Wrapper

This script provides a Python interface to run the standalone SAP VBS script
without requiring the xlsm file. It can be integrated into the TAWA orchestrator
or used independently.

Usage:
    python sap_standalone_wrapper.py [input_file_path]
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path


def run_sap_standalone_script(input_file_path=None):
    """
    Run the standalone SAP VBS script
    
    Args:
        input_file_path (str): Path to the input Excel file
        
    Returns:
        bool: True if successful, False otherwise
    """
    # Get the directory where this script is located
    script_dir = Path(__file__).parent
    
    # Default input file if not provided
    if input_file_path is None:
        input_file_path = script_dir.parent / "data" / "input_data.xlsx"
    
    # Convert to string for subprocess
    input_file_path = str(input_file_path)
    
    # Check if input file exists
    if not os.path.exists(input_file_path):
        print(f"Error: Input file not found: {input_file_path}")
        return False
    
    # Path to the VBS script
    vbs_script_path = script_dir / "sap_standalone_script.vbs"
    
    if not vbs_script_path.exists():
        print(f"Error: VBS script not found: {vbs_script_path}")
        return False
    
    print("=" * 50)
    print("SAP Standalone Script Runner")
    print("=" * 50)
    print(f"Input file: {input_file_path}")
    print(f"VBS script: {vbs_script_path}")
    print()
    print("Starting SAP processing...")
    print()
    
    try:
        # Run the VBS script using cscript
        result = subprocess.run([
            "cscript", 
            "//nologo", 
            str(vbs_script_path), 
            input_file_path
        ], capture_output=True, text=True, cwd=str(script_dir))
        
        # Print the output
        if result.stdout:
            print(result.stdout)
        
        if result.stderr:
            print("Errors/Warnings:")
            print(result.stderr)
        
        # Check if successful
        if result.returncode == 0:
            print()
            print("=" * 50)
            print("SAP processing completed successfully!")
            print("=" * 50)
            return True
        else:
            print()
            print("=" * 50)
            print(f"SAP processing failed with error code: {result.returncode}")
            print("=" * 50)
            return False
            
    except FileNotFoundError:
        print("Error: cscript not found. Please ensure Windows Script Host is installed.")
        return False
    except Exception as e:
        print(f"Error running SAP script: {e}")
        return False


def main():
    """Main function to parse arguments and run the script"""
    parser = argparse.ArgumentParser(
        description="SAP Standalone Script Python Wrapper",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python sap_standalone_wrapper.py                                    # Use default input file
    python sap_standalone_wrapper.py data/my_input.xlsx                 # Use specific input file
    python sap_standalone_wrapper.py "D:\\File\\AI\\TAWA\\data\\test.xlsx"  # Use absolute path
        """
    )
    
    parser.add_argument(
        "input_file",
        nargs="?",
        help="Path to the input Excel file (optional, uses default if not provided)"
    )
    
    args = parser.parse_args()
    
    # Run the SAP standalone script
    success = run_sap_standalone_script(args.input_file)
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
