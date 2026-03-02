#!/usr/bin/env python3
"""
Simple path verification script (no external dependencies required)
Tests basic path configurations without requiring database or other dependencies
"""

import sys
import os
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

print("🔍 TAWA Path Configuration Test")
print("=" * 40)

try:
    # Test importing config modules
    from config.paths import path_config
    print("✅ Path configuration imported successfully")
    
    print(f"\n📁 Project paths:")
    print(f"  Root: {path_config.base_dir}")
    print(f"  Input: {path_config.input_pdfs_dir}")
    print(f"  Output: {path_config.gemini_output_dir}")
    print(f"  Reports: {path_config.reports_dir}")
    
    # Test directory creation
    print(f"\n🛠️ Testing directory creation...")
    path_config.ensure_directories()
    
    # Verify directories exist
    test_dirs = [
        ("Input PDFs", path_config.input_pdfs_dir),
        ("Gemini Output", path_config.gemini_output_dir), 
        ("Reports", path_config.reports_dir),
    ]
    
    all_good = True
    for name, dir_path in test_dirs:
        if dir_path.exists():
            print(f"  ✅ {name}: {dir_path}")
        else:
            print(f"  ❌ {name}: {dir_path}")
            all_good = False
    
    # Test model path
    model_path = project_root / "models" / "digit_model.h5"
    if model_path.exists():
        print(f"  ✅ Model file: {model_path}")
    else:
        print(f"  ⚠️ Model file: {model_path} (not found - OK for macOS)")
    
    if all_good:
        print(f"\n🎯 All path configurations working correctly!")
    else:
        print(f"\n⚠️ Some paths have issues - check above")
        
except Exception as e:
    print(f"❌ Error: {e}")
    print("Make sure you're running from the TAWA project root directory")
    sys.exit(1)