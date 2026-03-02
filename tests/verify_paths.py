#!/usr/bin/env python3
"""
Path configuration verification script
Tests that all path configurations work correctly and directories can be created/accessed
"""

import sys
import os
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

try:
    from config.paths import path_config
    from config.database import db_config
    
    print("🔍 TAWA Path Configuration Verification")
    print("=" * 50)
    
    print(f"📁 Project root: {path_config.base_dir}")
    print(f"📄 Input PDFs: {path_config.input_pdfs_dir}")
    print(f"📤 Processed PDFs: {path_config.processed_pdfs_dir}")
    print(f"🤖 Gemini output: {path_config.gemini_output_dir}")
    print(f"📊 Reports: {path_config.reports_dir}")
    
    # Test directory creation
    print("\n🛠️ Testing directory creation...")
    try:
        path_config.ensure_directories()
        print("✅ All directories created successfully")
        
        # Test that all directories exist
        directories = [
            ("Input PDFs", path_config.input_pdfs_dir),
            ("Processed PDFs", path_config.processed_pdfs_dir),
            ("Gemini Output", path_config.gemini_output_dir),
            ("Reports", path_config.reports_dir),
        ]
        
        print("\n📋 Directory status:")
        for name, path in directories:
            status = "✅" if path.exists() else "❌"
            print(f"  {status} {name}: {path}")
            
    except Exception as e:
        print(f"❌ Error creating directories: {e}")
    
    # Test model file path
    print("\n🤖 Testing model file access...")
    model_path = Path("models/digit_model.h5")
    if model_path.exists():
        print(f"✅ Model file found: {model_path}")
    else:
        print(f"⚠️ Model file not found: {model_path}")
        print("   This is OK if running on macOS or if model is not needed")
    
    # Test database connection
    print("\n💾 Testing database connection...")
    try:
        if db_config.connect():
            print("✅ Database connection successful")
        else:
            print("❌ Database connection failed")
    except Exception as e:
        print(f"⚠️ Database error: {e}")
        print("   Check if MongoDB is running and MONGO_URL is configured")
    
    print("\n🎯 Path configuration verification complete!")
    
except ImportError as e:
    print(f"❌ Import error: {e}")
    print("Make sure you're running from the project root directory")
    sys.exit(1)
except Exception as e:
    print(f"❌ Unexpected error: {e}")
    sys.exit(1)