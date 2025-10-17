#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
修复编码问题的脚本
将所有Unicode字符替换为ASCII字符
"""
import os
import re
from pathlib import Path

def fix_unicode_chars(text):
    """替换Unicode字符为ASCII字符"""
    replacements = {
        '✓': '[OK]',
        '✗': '[ERROR]', 
        '→': '->',
        '⚠': '[WARNING]',
        '↑': '^',
        '↓': 'v',
        '←': '<-',
        '→': '->'
    }
    
    for unicode_char, ascii_replacement in replacements.items():
        text = text.replace(unicode_char, ascii_replacement)
    
    return text

def fix_file_encoding(file_path):
    """修复单个文件的编码问题"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 替换Unicode字符
        fixed_content = fix_unicode_chars(content)
        
        # 写回文件
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(fixed_content)
        
        print(f"[OK] Fixed encoding in: {file_path}")
        return True
        
    except Exception as e:
        print(f"[ERROR] Failed to fix {file_path}: {e}")
        return False

def main():
    """修复所有Python文件的编码问题"""
    print("="*80)
    print("Fixing Unicode encoding issues in Python files")
    print("="*80)
    
    # 需要修复的文件列表
    files_to_fix = [
        "src/orchestrator_legacy/preprocess_csv.py",
        "src/services/lt21.py", 
        "src/services/lt11.py",
        "main.py"
    ]
    
    fixed_count = 0
    
    for file_path in files_to_fix:
        if Path(file_path).exists():
            if fix_file_encoding(file_path):
                fixed_count += 1
        else:
            print(f"[WARNING] File not found: {file_path}")
    
    print("="*80)
    print(f"Fixed {fixed_count}/{len(files_to_fix)} files")
    print("="*80)

if __name__ == "__main__":
    main()

