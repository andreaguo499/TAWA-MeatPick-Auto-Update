#!/usr/bin/env python3
"""
Test script for the new orchestrators/main.py
Demonstrates the CLI interface and functionality
"""

import subprocess
import sys
from pathlib import Path

def run_command(cmd, description):
    """Run a command and display results"""
    print(f"\n{'='*60}")
    print(f"Testing: {description}")
    print(f"Command: {cmd}")
    print(f"{'='*60}")
    
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=Path(__file__).parent.parent)
        
        print("STDOUT:")
        print(result.stdout)
        
        if result.stderr:
            print("STDERR:")
            print(result.stderr)
        
        print(f"Return code: {result.returncode}")
        
        return result.returncode == 0
        
    except Exception as e:
        print(f"Error running command: {e}")
        return False


def main():
    """Test the main.py CLI interface"""
    print("Testing TAWA Orchestrator Main CLI Interface")
    print("=" * 60)
    
    # Test cases
    test_cases = [
        ("python -m orchestrators.main --help", "Help message"),
        ("python -m orchestrators.main --dry-run --run loop1", "Dry run loop1 only"),
        ("python -m orchestrators.main --env PRD --dry-run", "Production environment with dry run"),
        ("python -m orchestrators.main --run all --dry-run", "All loops in dry run mode"),
    ]
    
    success_count = 0
    total_count = len(test_cases)
    
    for cmd, description in test_cases:
        if run_command(cmd, description):
            success_count += 1
        print()
    
    print(f"\n{'='*60}")
    print("TEST SUMMARY")
    print(f"{'='*60}")
    print(f"Total tests: {total_count}")
    print(f"Successful: {success_count}")
    print(f"Failed: {total_count - success_count}")
    
    if success_count == total_count:
        print("All tests passed! ✅")
    else:
        print("Some tests failed! ❌")
    
    return success_count == total_count


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
