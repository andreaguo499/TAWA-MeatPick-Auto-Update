#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试新的滚动LT12查询逻辑
"""

import sys
import io
import pandas as pd
from pathlib import Path

# 设置标准输出为UTF-8编码（解决Windows控制台中文显示问题）
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent / 'src'))

def test_scrolling_lt12():
    """测试新的滚动LT12查询逻辑"""
    print("="*80)
    print("Testing New Scrolling LT12 Query Logic")
    print("="*80)
    
    # 从您的表格数据中提取预期的Article列表
    expected_articles = {
        '2612000': [
            '1320070',  # 成功匹配
            '1320550',  # 未匹配
            '1320140',  # 未匹配
            '1316260',  # 成功匹配
            '3171880',  # 未匹配
            '1328460',  # 未匹配
            '3171250',  # 未匹配
            '3171330',  # 未匹配
            '1320221',  # 未匹配
            '1320620',  # 未匹配
            '1320267',  # 未匹配
            '1320010'   # 成功匹配
        ],
        '2612001': [
            '1310165',  # 未匹配
            '1330354'   # 成功匹配
        ]
    }
    
    print("Expected Articles by TO:")
    for to_num, articles in expected_articles.items():
        print(f"  TO {to_num}: {len(articles)} articles")
        print(f"    {articles}")
    
    # 导入SAP查询函数
    try:
        from src.orchestrator_legacy.preprocess_csv import query_lt12_items, get_sap_session
        print("\n[OK] Successfully imported SAP query functions")
    except ImportError as e:
        print(f"[ERROR] Failed to import SAP functions: {e}")
        return
    
    # 连接SAP
    print("\nConnecting to SAP...")
    session = get_sap_session()
    if not session:
        print("[ERROR] Could not connect to SAP")
        return
    print("[OK] SAP session connected")
    
    # 测试每个TO的查询
    for to_number, expected_articles_list in expected_articles.items():
        print(f"\n{'='*60}")
        print(f"Testing TO: {to_number} with NEW SCROLLING LOGIC")
        print(f"{'='*60}")
        
        print(f"Expected {len(expected_articles_list)} articles in SAP:")
        for article in expected_articles_list:
            print(f"  - {article}")
        
        # 查询SAP（使用新的滚动逻辑）
        print(f"\nQuerying SAP LT12 for TO {to_number} with scrolling...")
        sap_items = query_lt12_items(session, to_number, "SC1")
        
        if not sap_items:
            print(f"[ERROR] No items found in SAP for TO {to_number}")
            continue
        
        print(f"\nSAP returned {len(sap_items)} items:")
        sap_articles = []
        for article, to_item in sap_items:
            print(f"  - Article: {article}, TO item: {to_item}")
            sap_articles.append(article)
        
        # 对比分析
        print(f"\nComparison Analysis:")
        print(f"Expected articles: {len(expected_articles_list)}")
        print(f"SAP returned articles: {len(sap_articles)}")
        
        # 找到匹配的
        matched = set(expected_articles_list) & set(sap_articles)
        print(f"Matched articles: {len(matched)}")
        for article in sorted(matched):
            print(f"  ✅ {article}")
        
        # 找到缺失的（在CSV中但不在SAP中）
        missing_in_sap = set(expected_articles_list) - set(sap_articles)
        if missing_in_sap:
            print(f"\nMissing in SAP ({len(missing_in_sap)}):")
            for article in sorted(missing_in_sap):
                print(f"  ❌ {article}")
        
        # 找到多余的（在SAP中但不在CSV中）
        extra_in_sap = set(sap_articles) - set(expected_articles_list)
        if extra_in_sap:
            print(f"\nExtra in SAP ({len(extra_in_sap)}):")
            for article in sorted(extra_in_sap):
                print(f"  ➕ {article}")
        
        # 计算成功率
        success_rate = len(matched) / len(expected_articles_list) * 100
        print(f"\nSuccess Rate: {success_rate:.1f}% ({len(matched)}/{len(expected_articles_list)})")
        
        if success_rate >= 90:
            print("🎉 Excellent! Most articles found!")
        elif success_rate >= 70:
            print("👍 Good! Most articles found!")
        else:
            print("⚠️  Some articles still missing")
        
        # 等待用户确认继续
        input(f"\nPress Enter to continue to next TO...")
    
    print(f"\n{'='*80}")
    print("Test completed!")
    print("="*80)

def main():
    """主函数"""
    test_scrolling_lt12()

if __name__ == "__main__":
    main()


