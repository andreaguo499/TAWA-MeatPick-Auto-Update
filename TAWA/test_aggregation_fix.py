#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试新的聚合逻辑
验证Item为空的记录保持独立
"""

import sys
import io
import pandas as pd
from pathlib import Path

# 设置标准输出为UTF-8编码（解决Windows控制台中文显示问题）
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def test_new_aggregation_logic():
    """测试新的聚合逻辑"""
    print("="*80)
    print("Testing New Aggregation Logic - Item Empty Records Stay Independent")
    print("="*80)
    
    # 模拟原始数据（包含Item为空和有值的记录）
    test_data = {
        'Page Number': [1, 1, 1, 1, 1, 2, 2],
        'TO': ['2612000', '2612000', '2612000', '2612000', '2612000', '2612001', '2612001'],
        'TO item': ['', '4', '2', '3', '5', '2', ''],
        'OB': ['801313038', '801313038', '801313038', '801313038', '801313038', '801313038', '801313038'],
        'Ship To': ['1009-CA', '1009-CA', '1009-CA', '1009-CA', '1009-CA', '1009-CA', '1009-CA'],
        'Item': ['', '10', '40', '120', '90', '140', ''],
        'Article': ['1320550', '1320070', '1316260', '1320010', '1320221', '1330354', '1320140'],
        'UOM': ['LB', 'LB', 'LB', 'LB', 'LB', 'LB', 'LB'],
        'Ordered': [2, 1, 3, 1, 10, 3, 3],
        'Picked': [58.6, 69.3, 66.15, 98.5, 303.84, 120, 199.54],
        'Operation': ['TORECREATE', 'TORECREATE', 'TORECREATE', 'TORECREATE', 'TORECREATE', 'TORECREATE', 'TORECREATE'],
        'Dif': ['-56.6', '-68.3', '-63.15', '-97.5', '-293.84', '-117', '-196.54']
    }
    
    df = pd.DataFrame(test_data)
    print("Original data:")
    print(df[['TO', 'TO item', 'OB', 'Item', 'Article', 'Ordered', 'Picked', 'Operation']])
    
    # 应用新的聚合逻辑
    print(f"\nApplying new aggregation logic...")
    
    # 定义列名常量
    COL_OB = "OB"
    COL_ITEM = "Item"
    COL_ARTICLE = "Article"
    COL_PICKED = "Picked"
    COL_ORDERED = "Ordered"
    COL_OP = "Operation"
    COL_DIF = "Dif"
    
    # 创建增强的聚合键
    def create_aggregation_key(row):
        ob = str(row[COL_OB]).strip()
        item = str(row[COL_ITEM]).strip()
        article = str(row[COL_ARTICLE]).strip()
        
        if not item:  # Item 为空时，使用 OB + Article 作为唯一键
            return f"{ob}_{article}"
        else:  # Item 有值时，使用 OB + Item 作为键
            return f"{ob}_{item}"
    
    df["AggKey"] = df.apply(create_aggregation_key, axis=1)
    df = df.sort_values(by=["AggKey"], kind="mergesort")
    
    print(f"Aggregation keys created:")
    print(df[['TO', 'TO item', 'OB', 'Item', 'Article', 'AggKey']])
    
    print(f"\nItem为空的行数: {(df[COL_ITEM].str.strip() == '').sum()}")
    print(f"Item有值的行数: {(df[COL_ITEM].str.strip() != '').sum()}")
    
    # 聚合 Picked 数量
    picked_sum = df.groupby("AggKey", sort=False)[COL_PICKED].sum(min_count=1).rename("Picked_sum")
    
    # 合并 Operations
    def merge_op(series: pd.Series) -> str:
        up = series.str.upper()
        return "TORECREATE" if (up == "TORECREATE").any() else series.iloc[0]
    
    op_merged = df.groupby("AggKey", sort=False)[COL_OP].apply(merge_op).rename("Operation_merged")
    
    # 获取代表性行
    rep = df.drop_duplicates(subset=["AggKey"], keep="first").copy()
    
    # 合并聚合结果
    rep = rep.merge(picked_sum, left_on="AggKey", right_index=True, how="left")
    rep = rep.merge(op_merged, left_on="AggKey", right_index=True, how="left")
    
    # 更新聚合值
    rep[COL_PICKED] = rep["Picked_sum"]
    rep[COL_OP] = rep["Operation_merged"]
    
    # 重新计算 Dif 列
    print("Recalculating Dif column after aggregation...")
    rep[COL_DIF] = pd.to_numeric(rep[COL_ORDERED], errors='coerce') - pd.to_numeric(rep[COL_PICKED], errors='coerce')
    rep[COL_DIF] = rep[COL_DIF].astype(str)
    
    # 清理临时列
    rep = rep.drop(columns=["Picked_sum", "Operation_merged", "AggKey"], errors="ignore")
    
    # 排序输出
    final = rep.sort_values([COL_OB, COL_ITEM], kind="mergesort").reset_index(drop=True)
    
    print(f"\nAggregated result:")
    print(final[['TO', 'TO item', 'OB', 'Item', 'Article', 'Ordered', 'Picked', 'Operation', 'Dif']])
    
    # 验证结果
    print(f"\nVerification:")
    print(f"Original rows: {len(df)}")
    print(f"Aggregated rows: {len(final)}")
    
    # 检查Item为空的记录是否保持独立
    item_empty_rows = final[final[COL_ITEM].str.strip() == '']
    print(f"Item为空的记录数: {len(item_empty_rows)}")
    
    if len(item_empty_rows) > 0:
        print("Item为空的记录详情:")
        for _, row in item_empty_rows.iterrows():
            print(f"  - Article: {row[COL_ARTICLE]}, Picked: {row[COL_PICKED]}, Dif: {row[COL_DIF]}")
    
    # 检查是否有错误的聚合
    print(f"\nChecking for incorrect aggregation...")
    for _, row in final.iterrows():
        if row[COL_ITEM].strip() == '':
            # Item为空的记录应该保持原始的Picked值
            original_row = df[(df[COL_ARTICLE] == row[COL_ARTICLE]) & (df[COL_ITEM].str.strip() == '')]
            if not original_row.empty:
                original_picked = original_row[COL_PICKED].iloc[0]
                current_picked = row[COL_PICKED]
                if abs(original_picked - current_picked) < 0.01:
                    print(f"  [OK] Article {row[COL_ARTICLE]}: Picked value preserved ({current_picked})")
                else:
                    print(f"  [ERROR] Article {row[COL_ARTICLE]}: Picked value changed from {original_picked} to {current_picked}")

def main():
    """主测试函数"""
    test_new_aggregation_logic()
    
    print("\n" + "="*80)
    print("Test completed!")
    print("="*80)

if __name__ == "__main__":
    main()


