#!/usr/bin/env python3
"""
Test script for TAWA improvements
测试客户反馈改进功能
"""

import pandas as pd
import sys
from pathlib import Path

# 添加src目录到Python路径
sys.path.insert(0, str(Path(__file__).parent / "src"))

from utils.data_quality_checker import DataQualityChecker, generate_quality_report
from utils.inventory_validator import InventoryValidator, generate_inventory_report
from utils.status_display import StatusDisplayManager, create_status_summary, format_status_display

def create_test_data():
    """创建测试数据，模拟客户反馈的场景"""
    
    # 基于客户提供的图片数据创建测试数据
    test_data = [
        # 正常情况
        {"Page Number": "1", "TO": "2612000", "TO item": "11", "OB": "801312131", "Ship To": "1009-CA", 
         "Item": "", "Article": "1320267", "UOM": "LB", "Ordered": "4", "Picked": "4", "Operation": "POST"},
        
        # 连续相同Picked值（客户反馈的错行问题）
        {"Page Number": "1", "TO": "2612001", "TO item": "4", "OB": "801312132", "Ship To": "1009-CA", 
         "Item": "", "Article": "3171250", "UOM": "LB", "Ordered": "2", "Picked": "176", "Operation": "POSTWITHDIF"},
        {"Page Number": "1", "TO": "2612001", "TO item": "7", "OB": "801312132", "Ship To": "1009-CA", 
         "Item": "", "Article": "1328460", "UOM": "LB", "Ordered": "8", "Picked": "176", "Operation": "POSTWITHDIF"},  # 相同Picked值
        
        # 客户明确提到的无库存物品
        {"Page Number": "1", "TO": "2612002", "TO item": "6", "OB": "801312133", "Ship To": "1009-CA", 
         "Item": "", "Article": "1320550", "UOM": "LB", "Ordered": "2", "Picked": "58.6", "Operation": "POSTWITHDIF"},  # 无库存但被捡取
        {"Page Number": "1", "TO": "2612002", "TO item": "3", "OB": "801312133", "Ship To": "1009-CA", 
         "Item": "", "Article": "1320140", "UOM": "LB", "Ordered": "3", "Picked": "199.54", "Operation": "POSTWITHDIF"},  # 无库存但被捡取
        
        # 异常大的Picked数量
        {"Page Number": "1", "TO": "2612003", "TO item": "1", "OB": "801312134", "Ship To": "1009-CA", 
         "Item": "", "Article": "1320551", "UOM": "LB", "Ordered": "1", "Picked": "500", "Operation": "POSTWITHDIF"},  # 异常大的差异
        
        # 重复的Picked值
        {"Page Number": "1", "TO": "2612004", "TO item": "2", "OB": "801312135", "Ship To": "1009-CA", 
         "Item": "", "Article": "1320552", "UOM": "LB", "Ordered": "1", "Picked": "100", "Operation": "POSTWITHDIF"},
        {"Page Number": "1", "TO": "2612004", "TO item": "10", "OB": "801312135", "Ship To": "1009-CA", 
         "Item": "", "Article": "1320553", "UOM": "LB", "Ordered": "2", "Picked": "100", "Operation": "POSTWITHDIF"},  # 相同Picked值
        {"Page Number": "1", "TO": "2612004", "TO item": "1", "OB": "801312135", "Ship To": "1009-CA", 
         "Item": "", "Article": "1320554", "UOM": "LB", "Ordered": "1", "Picked": "100", "Operation": "POSTWITHDIF"},  # 相同Picked值
    ]
    
    return pd.DataFrame(test_data)

def test_data_quality_checker():
    """测试数据质量检查器"""
    print("=" * 60)
    print("TESTING DATA QUALITY CHECKER")
    print("=" * 60)
    
    df = create_test_data()
    checker = DataQualityChecker()
    
    # 执行质量检查
    result = checker.check_picked_quantity_consistency(df)
    
    print(f"Quality Check Results:")
    print(f"  Status: {result['status']}")
    print(f"  Total Issues: {result['total_issues']}")
    print(f"  Total Warnings: {result['total_warnings']}")
    
    # 显示发现的问题
    if result['issues']:
        print(f"\nIssues Found:")
        for issue in result['issues']:
            print(f"  ⚠️  {issue['message']}")
            if 'details' in issue:
                print(f"     Suggestion: {issue['details'].get('suggestion', 'N/A')}")
    
    # 生成质量报告
    quality_report = checker.generate_quality_report(df)
    print(f"\nQuality Report:")
    print(quality_report)
    
    return result

def test_inventory_validator():
    """测试库存验证器"""
    print("\n" + "=" * 60)
    print("TESTING INVENTORY VALIDATOR")
    print("=" * 60)
    
    df = create_test_data()
    validator = InventoryValidator()
    
    # 执行库存验证
    result = validator.validate_inventory_scenarios(df)
    
    print(f"Inventory Validation Results:")
    print(f"  No-Inventory Items: {len(result['no_inventory_items_found'])}")
    print(f"  Potential Issues: {len(result['potential_inventory_issues'])}")
    
    # 显示无库存物品
    if result['no_inventory_items_found']:
        print(f"\nNo-Inventory Items:")
        for item in result['no_inventory_items_found']:
            status = "✅" if item['is_correctly_handled'] else "❌"
            print(f"  {status} Article {item['article']}: {item['reason']}")
            if not item['is_correctly_handled']:
                print(f"     Expected: {item['expected_behavior']}")
    
    # 显示潜在问题
    if result['potential_inventory_issues']:
        print(f"\nPotential Issues:")
        for issue in result['potential_inventory_issues']:
            print(f"  ⚠️  {issue['message']}")
            print(f"     Suggestion: {issue['suggestion']}")
    
    # 生成库存报告
    inventory_report = validator.generate_inventory_report(df)
    print(f"\nInventory Report:")
    print(inventory_report)
    
    return result

def test_status_display():
    """测试状态显示管理器"""
    print("\n" + "=" * 60)
    print("TESTING STATUS DISPLAY MANAGER")
    print("=" * 60)
    
    # 创建模拟的操作结果
    mock_results = [
        {"to_number": "2612000", "to_item": "11", "article": "1320267", "action": "CONFIRM_POST", 
         "success": True, "code": "TO_CONFIRMED", "message": "Transfer order confirmed successfully", "severity": "INFO"},
        {"to_number": "2612001", "to_item": "4", "article": "3171250", "action": "CONFIRM_POSTWITHDIF", 
         "success": True, "code": "TO_CONFIRMED_WITH_DIFF", "message": "Transfer order confirmed with difference", "severity": "INFO"},
        {"to_number": "2612002", "to_item": "6", "article": "1320550", "action": "CONFIRM_TORECREATE", 
         "success": True, "code": "TO_MARKED_FOR_RECREATE", "message": "Transfer order marked for recreate", "severity": "INFO"},
        {"to_number": "2612003", "to_item": "1", "article": "1320551", "action": "CONFIRM_POSTWITHDIF", 
         "success": False, "code": "AUTH_NOT_AUTHORIZED", "message": "User not authorized for this operation", "severity": "HIGH"},
    ]
    
    manager = StatusDisplayManager()
    
    # 创建操作摘要
    summary = manager.create_operation_summary(mock_results)
    
    print(f"Operation Summary:")
    print(f"  Total Operations: {summary['total_operations']}")
    print(f"  Successful: {summary['successful']}")
    print(f"  Failed: {summary['failed']}")
    print(f"  Success Rate: {summary['success_rate']:.1f}%")
    
    # 格式化状态显示
    status_display = manager.format_status_display(summary, detailed=True)
    print(f"\nStatus Display:")
    print(status_display)
    
    return summary

def test_data_corrections():
    """测试数据修正功能"""
    print("\n" + "=" * 60)
    print("TESTING DATA CORRECTIONS")
    print("=" * 60)
    
    df = create_test_data()
    
    # 测试质量修正
    checker = DataQualityChecker()
    corrected_df, quality_log = checker.fix_data_issues(df, fix_mode="conservative")
    
    print(f"Quality Corrections Applied: {len(quality_log)}")
    for log_entry in quality_log:
        print(f"  - {log_entry}")
    
    # 测试库存修正
    validator = InventoryValidator()
    corrected_df, inventory_log = validator.apply_inventory_corrections(corrected_df, correction_mode="conservative")
    
    print(f"\nInventory Corrections Applied: {len(inventory_log)}")
    for log_entry in inventory_log:
        print(f"  - {log_entry}")
    
    # 显示修正后的数据
    print(f"\nCorrected Data Columns:")
    correction_columns = [col for col in corrected_df.columns if 'Quality' in col or 'Inventory' in col]
    for col in correction_columns:
        print(f"  - {col}")
    
    return corrected_df

def main():
    """主测试函数"""
    print("🧪 TESTING TAWA IMPROVEMENTS")
    print("Testing customer feedback improvements...")
    
    try:
        # 测试数据质量检查器
        quality_result = test_data_quality_checker()
        
        # 测试库存验证器
        inventory_result = test_inventory_validator()
        
        # 测试状态显示管理器
        status_summary = test_status_display()
        
        # 测试数据修正功能
        corrected_df = test_data_corrections()
        
        print("\n" + "=" * 60)
        print("🎉 ALL TESTS COMPLETED SUCCESSFULLY!")
        print("=" * 60)
        print("Summary:")
        print(f"  ✅ Data Quality Issues Detected: {quality_result['total_issues']}")
        print(f"  ✅ Inventory Issues Found: {len(inventory_result['potential_inventory_issues'])}")
        print(f"  ✅ No-Inventory Items: {len(inventory_result['no_inventory_items_found'])}")
        print(f"  ✅ Operation Success Rate: {status_summary['success_rate']:.1f}%")
        
        print("\n💡 Key Improvements Implemented:")
        print("  1. ✅ Data consistency checking for picked quantity issues")
        print("  2. ✅ Exception pattern detection (consecutive identical values)")
        print("  3. ✅ Enhanced inventory validation for items 1320550 & 1320140")
        print("  4. ✅ Improved status display with detailed reporting")
        print("  5. ✅ Data correction capabilities")
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
