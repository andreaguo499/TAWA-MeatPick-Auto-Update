#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试新的 NO_STOCK 逻辑
验证基于 TO item 状态的 Operation 计算
"""

import sys
import io
import pandas as pd
from pathlib import Path
from decimal import Decimal

# 设置标准输出为UTF-8编码（解决Windows控制台中文显示问题）
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def _to_dec(x):
    """Convert to Decimal safely"""
    try:
        return Decimal(str(x).strip())
    except Exception:
        return None

def test_no_stock_logic():
    """测试新的 NO_STOCK 逻辑"""
    print("="*80)
    print("Testing Enhanced NO_STOCK Logic")
    print("="*80)
    
    # 模拟测试数据
    test_data = {
        'TO': ['2612000', '2612000', '2612000', '2612000', '2612000', '2612000'],
        'TO item': ['4', '', '', '2', '10', ''],
        'Article': ['1320070', '1320550', '1320140', '1316260', '3171880', '1328460'],
        'Ordered': [1, 2, 3, 3, 3, 8],
        'Picked': [69.3, 58.6, 199.54, 66.15, 101.2, 176],
        'Operation': ['', '', '', '', '', ''],
        'Dif': ['', '', '', '', '', '']
    }
    
    df = pd.DataFrame(test_data)
    print("Test data:")
    print(df[['TO', 'TO item', 'Article', 'Ordered', 'Picked', 'Operation']])
    
    # 应用新的 Operation 计算逻辑
    print(f"\nApplying enhanced NO_STOCK logic...")
    
    for i, row in df.iterrows():
        p, o = _to_dec(row['Picked']), _to_dec(row['Ordered'])
        to_item = str(row['TO item']).strip()
        
        # Calculate Dif column (Ordered - Picked)
        if p is not None and o is not None:
            dif_value = o - p
            df.at[i, 'Dif'] = str(dif_value)
        else:
            df.at[i, 'Dif'] = ""
        
        # Calculate operation with enhanced NO_STOCK logic
        if p is None or o is None:
            df.at[i, 'Operation'] = "INVALID"
        elif p == 0:
            # 真正的无库存：picked = 0
            df.at[i, 'Operation'] = "NO_STOCK"
        elif not to_item or to_item == "":
            # SAP中找不到TO item，但CSV中有picked数量
            df.at[i, 'Operation'] = "NO_STOCK"
            print(f"  [DEBUG] Row {i}: Article {row['Article']} marked as NO_STOCK (TO item not found in SAP)")
        elif p == o:
            df.at[i, 'Operation'] = "POST"
        elif p < o:
            # 短拣：picked < ordered，带差异确认
            df.at[i, 'Operation'] = "POSTWITHDIF"
        else:
            # 超拣：picked > ordered，用0确认并标记重建TO
            df.at[i, 'Operation'] = "TORECREATE"
    
    print(f"\nResults after applying enhanced logic:")
    print(df[['TO', 'TO item', 'Article', 'Ordered', 'Picked', 'Operation', 'Dif']])
    
    # 验证结果
    print(f"\nVerification:")
    
    # 检查 NO_STOCK 标记
    no_stock_rows = df[df['Operation'] == 'NO_STOCK']
    print(f"NO_STOCK rows: {len(no_stock_rows)}")
    for _, row in no_stock_rows.iterrows():
        print(f"  - Article {row['Article']}: TO item='{row['TO item']}', Picked={row['Picked']}")
    
    # 检查 TORECREATE 标记
    to_recreate_rows = df[df['Operation'] == 'TORECREATE']
    print(f"TORECREATE rows: {len(to_recreate_rows)}")
    for _, row in to_recreate_rows.iterrows():
        print(f"  - Article {row['Article']}: TO item='{row['TO item']}', Picked={row['Picked']}")
    
    # 预期结果验证
    print(f"\nExpected vs Actual:")
    expected_results = {
        '1320070': 'TORECREATE',  # TO item=4, Picked > Ordered
        '1320550': 'NO_STOCK',    # TO item=空, SAP中找不到
        '1320140': 'NO_STOCK',    # TO item=空, SAP中找不到
        '1316260': 'TORECREATE',  # TO item=2, Picked > Ordered
        '3171880': 'TORECREATE',  # TO item=10, Picked > Ordered
        '1328460': 'NO_STOCK'     # TO item=空, SAP中找不到
    }
    
    for article, expected_op in expected_results.items():
        actual_op = df[df['Article'] == article]['Operation'].iloc[0]
        status = "✅" if actual_op == expected_op else "❌"
        print(f"  {article}: Expected={expected_op}, Actual={actual_op} {status}")

def main():
    """主函数"""
    test_no_stock_logic()
    
    print("\n" + "="*80)
    print("Test completed!")
    print("="*80)

if __name__ == "__main__":
    main()


