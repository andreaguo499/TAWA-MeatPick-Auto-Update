#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试修复效果的脚本
验证 Dif 列计算和 Item 列匹配的修复
"""

import sys
import io
import pandas as pd
from pathlib import Path

# 设置标准输出为UTF-8编码（解决Windows控制台中文显示问题）
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def test_dif_calculation():
    """测试 Dif 列计算修复"""
    print("="*60)
    print("Testing Dif Column Calculation Fix")
    print("="*60)
    
    # 模拟聚合后的数据
    test_data = {
        'OB': ['801313038', '801313038', '801313038'],
        'Item': ['', '10', '40'],
        'Article': ['1320550', '1320070', '1316260'],
        'Ordered': [2, 1, 3],
        'Picked': [1175.63, 69.3, 66.15],
        'Dif': ['-56.6', '-68.3', '-63.15']  # 旧的错误值
    }
    
    df = pd.DataFrame(test_data)
    print("Data before fix:")
    print(df[['OB', 'Item', 'Article', 'Ordered', 'Picked', 'Dif']])
    
    # 应用修复逻辑
    print("\nApplying fix logic...")
    df['Dif'] = pd.to_numeric(df['Ordered'], errors='coerce') - pd.to_numeric(df['Picked'], errors='coerce')
    df['Dif'] = df['Dif'].astype(str)
    
    print("Data after fix:")
    print(df[['OB', 'Item', 'Article', 'Ordered', 'Picked', 'Dif']])
    
    # 验证结果
    expected_dif = [-1173.63, -68.3, -63.15]
    actual_dif = [float(x) for x in df['Dif']]
    
    print(f"\nVerification results:")
    for i, (expected, actual) in enumerate(zip(expected_dif, actual_dif)):
        status = "[OK]" if abs(expected - actual) < 0.01 else "[ERROR]"
        print(f"  Row {i+1}: Expected={expected}, Actual={actual} {status}")

def test_item_matching():
    """测试 Item 列匹配修复"""
    print("\n" + "="*60)
    print("Testing Item Column Matching Fix")
    print("="*60)
    
    # 模拟 CSV 数据
    csv_data = {
        'OB': ['801313038', '801313038', '801313038'],
        'Item': ['', '10', '40'],
        'Article': ['1320550', '1320070', '1316260'],
        'Transfer Order Number': ['', '', ''],
        'Transfer order item': ['', '', '']
    }
    
    # 模拟 Excel 数据（来自 LT23）
    excel_data = {
        'Dest.Storage Bin': ['801313038', '801313038', '801313038'],
        'Article': ['1320550', '1320070', '1316260'],
        'Transfer Order Number': ['2612000', '2612000', '2612000'],
        'Transfer order item': ['1', '4', '2']
    }
    
    df_csv = pd.DataFrame(csv_data)
    df_excel = pd.DataFrame(excel_data)
    
    print("CSV data (before matching):")
    print(df_csv[['OB', 'Item', 'Article', 'Transfer Order Number', 'Transfer order item']])
    
    print("\nExcel data (from LT23):")
    print(df_excel[['Dest.Storage Bin', 'Article', 'Transfer Order Number', 'Transfer order item']])
    
    # 应用修复的匹配逻辑
    print("\nApplying enhanced matching logic...")
    
    csv_ob_series = df_csv["OB"].astype(str).str.strip()
    csv_art_series = df_csv["Article"].astype(str).str.strip()
    csv_item_series = df_csv.get("Item", pd.Series([""] * len(df_csv))).astype(str).str.strip()
    
    matched_count = 0
    
    for _, row in df_excel.iterrows():
        bin_clean = str(row['Dest.Storage Bin']).strip()
        article = str(row['Article']).strip()
        ton = str(row['Transfer Order Number']).strip()
        toit = str(row['Transfer order item']).strip()
        
        # 增强匹配逻辑
        mask = (csv_ob_series == bin_clean) & (csv_art_series == article)
        
        # 如果没有精确匹配，尝试匹配 Item 为空的记录
        if mask.sum() == 0:
            mask = (csv_ob_series == bin_clean) & (csv_art_series == article) & (csv_item_series == "")
        
        if mask.sum() > 0:
            df_csv.loc[mask, 'Transfer Order Number'] = ton
            df_csv.loc[mask, 'Transfer order item'] = toit
            matched_count += mask.sum()
            print(f"  Match successful: OB={bin_clean}, Article={article} -> TO={ton}, Item={toit}")
    
    print(f"\nCSV data (after matching):")
    print(df_csv[['OB', 'Item', 'Article', 'Transfer Order Number', 'Transfer order item']])
    
    print(f"\nMatching statistics: {matched_count}/{len(df_csv)} rows successfully matched")

def main():
    """主测试函数"""
    print("TAWA Fix Verification Test")
    print("="*80)
    
    test_dif_calculation()
    test_item_matching()
    
    print("\n" + "="*80)
    print("Test completed!")
    print("="*80)

if __name__ == "__main__":
    main()