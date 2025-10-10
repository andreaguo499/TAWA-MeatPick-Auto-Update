#!/usr/bin/env python3
"""
TAWA Test Runner
Run all tests for the TAWA project
"""

import unittest
import sys
import os
from pathlib import Path

def run_all_tests():
    """Run all tests in the tests directory"""
    # Add project root to Python path
    project_root = Path(__file__).parent.parent
    sys.path.insert(0, str(project_root))
    
    # Discover and run tests
    loader = unittest.TestLoader()
    start_dir = Path(__file__).parent
    suite = loader.discover(start_dir, pattern='test_*.py')
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Return exit code
    return 0 if result.wasSuccessful() else 1

if __name__ == "__main__":
    print("TAWA Test Suite")
    print("=" * 50)
    
    exit_code = run_all_tests()
    
    print("=" * 50)
    if exit_code == 0:
        print("All tests passed! ✓")
    else:
        print("Some tests failed! ✗")
    
    sys.exit(exit_code)