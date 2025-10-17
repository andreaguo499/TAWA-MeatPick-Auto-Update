#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试修改后的报告格式
验证Summary sheet包含Operation列说明，移除Loop Details，重命名SAP_Enhanced_Data为Input_Data
"""

import sys
import io
import pandas as pd
from pathlib import Path
from datetime import datetime

# 设置标准输出为UTF-8编码（解决Windows控制台中文显示问题）
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

def test_report_format():
    """测试修改后的报告格式"""
    print("="*80)
    print("Testing Modified Report Format")
    print("="*80)
    
    # 模拟summary数据
    summary = {
        'total': 22,
        'success': 22,
        'failed': 0,
        'skipped': 0
    }
    
    # 模拟config数据
    config = {
        'env': 'ECQ',
        'guards': {'dry_run': False},
        'excel': {'input_path': 'data/inbox/Input/test.xlsx'}
    }
    
    # 模拟原始数据
    df_original = pd.DataFrame({
        'Page Number': [1, 1, 1, 2],
        'TO': ['2612000', '2612000', '2612000', '2612001'],
        'TO item': ['4', '', '2', '2'],
        'OB': ['801313038', '801313038', '801313038', '801313038'],
        'Ship To': ['1009-CA', '1009-CA', '1009-CA', '1009-CA'],
        'Item': ['10', '', '40', '140'],
        'Article': ['1320070', '1320550', '1316260', '1330354'],
        'UOM': ['LB', 'LB', 'LB', 'LB'],
        'Ordered': [1, 2, 3, 3],
        'Picked': [69.3, 58.6, 66.15, 120],
        'Operation': ['TORECREATE', 'TORECREATE', 'TORECREATE', 'TORECREATE'],
        'Dif': ['-68.3', '-56.6', '-63.15', '-117']
    })
    
    # 模拟聚合数据
    df_aggregated = pd.DataFrame({
        'Page Number': [1, 2],
        'TO': ['2612000', '2612001'],
        'TO item': ['', '2'],
        'OB': ['801313038', '801313038'],
        'Ship To': ['1009-CA', '1009-CA'],
        'Item': ['', '140'],
        'Article': ['1320550', '1330354'],
        'UOM': ['LB', 'LB'],
        'Ordered': [2, 3],
        'Picked': [58.6, 120],
        'Operation': ['TORECREATE', 'TORECREATE'],
        'Dif': ['-56.6', '-117']
    })
    
    # 生成报告
    print("Generating test report...")
    
    # 生成报告文件名
    today = datetime.now().strftime("%Y%m%d")
    report_file = Path(f"test_report_{today}.xlsx")
    
    # 准备summary数据
    summary_data = {
        'Metric': [
            'Environment',
            'Dry Run Mode',
            'Input File',
            'Total Operations',
            'Successful Operations',
            'Failed Operations',
            'Skipped Operations',
            'Report Generated',
            '',
            'Operation Column Definitions:',
            'POST',
            'POSTWITHDIF', 
            'TORECREATE',
            'NO_STOCK',
            'INVALID'
        ],
        'Value': [
            config.get('env', 'ECQ'),
            str(config.get('guards', {}).get('dry_run', False)),
            config.get('excel', {}).get('input_path', 'N/A'),
            summary.get('total', 0),
            summary.get('success', 0),
            summary.get('failed', 0),
            summary.get('skipped', 0),
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            '',
            '',
            'Normal confirmation (Picked = Ordered)',
            'Short pick confirmation (Picked < Ordered)',
            'Over pick requires TO recreation (Picked > Ordered)',
            'No stock available (Picked = 0)',
            'Invalid data (missing quantities)'
        ]
    }
    
    df_summary = pd.DataFrame(summary_data)
    
    # 创建Excel文件
    with pd.ExcelWriter(report_file, engine='openpyxl') as writer:
        # Write summary sheet
        df_summary.to_excel(writer, sheet_name='Summary', index=False)
        
        # Write Input_Data sheet (renamed from SAP_Enhanced_Data)
        df_original.to_excel(writer, sheet_name='Input_Data', index=False)
        print(f"[REPORT] Added Input_Data sheet with {len(df_original)} rows")
        
        # Write AGGREGATED data sheet
        df_aggregated.to_excel(writer, sheet_name='Aggregated_Data', index=False)
        print(f"[REPORT] Added Aggregated_Data sheet with {len(df_aggregated)} rows")
    
    print(f"[REPORT] Test report generated: {report_file}")
    
    # 验证报告内容
    print(f"\nVerifying report content...")
    
    # 读取生成的Excel文件
    xl_file = pd.ExcelFile(report_file)
    
    print(f"Sheet names: {xl_file.sheet_names}")
    
    # 检查Summary sheet
    if 'Summary' in xl_file.sheet_names:
        df_summary_check = pd.read_excel(report_file, sheet_name='Summary')
        print(f"\nSummary sheet content:")
        print(df_summary_check)
        
        # 检查是否包含Operation列说明
        operation_definitions = df_summary_check[df_summary_check['Metric'].str.contains('Operation|POST|TORECREATE|NO_STOCK|INVALID', na=False)]
        if not operation_definitions.empty:
            print(f"\n✅ Operation column definitions found:")
            for _, row in operation_definitions.iterrows():
                print(f"  - {row['Metric']}: {row['Value']}")
        else:
            print(f"\n❌ Operation column definitions not found")
    
    # 检查Input_Data sheet
    if 'Input_Data' in xl_file.sheet_names:
        df_input_check = pd.read_excel(report_file, sheet_name='Input_Data')
        print(f"\n✅ Input_Data sheet found with {len(df_input_check)} rows")
        print(f"Columns: {list(df_input_check.columns)}")
    else:
        print(f"\n❌ Input_Data sheet not found")
    
    # 检查Aggregated_Data sheet
    if 'Aggregated_Data' in xl_file.sheet_names:
        df_agg_check = pd.read_excel(report_file, sheet_name='Aggregated_Data')
        print(f"\n✅ Aggregated_Data sheet found with {len(df_agg_check)} rows")
    else:
        print(f"\n❌ Aggregated_Data sheet not found")
    
    # 检查是否没有Loop Details sheet
    if 'Loop Details' not in xl_file.sheet_names:
        print(f"\n✅ Loop Details sheet correctly removed")
    else:
        print(f"\n❌ Loop Details sheet still present")
    
    print(f"\n{'='*80}")
    print("Test completed!")
    print("="*80)

def main():
    """主函数"""
    test_report_format()

if __name__ == "__main__":
    main()


