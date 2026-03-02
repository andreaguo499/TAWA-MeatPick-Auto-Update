#!/usr/bin/env python3
"""
数据对比工具
对比CSV报告数据与网页API数据，找出差异原因
"""

import json
import csv
import os
from typing import Dict, Any, List
from config.paths import get_json_result_path


def load_csv_data(csv_path: str) -> List[Dict[str, Any]]:
    """加载CSV数据"""
    try:
        data = []
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                data.append(row)
        print(f"✅ 加载CSV数据: {len(data)} 行")
        return data
    except Exception as e:
        print(f"❌ 加载CSV失败: {e}")
        return []


def load_json_data(json_path: str) -> Dict[str, Any]:
    """加载JSON数据"""
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        print(f"✅ 加载JSON数据: {type(data)}")
        return data
    except Exception as e:
        print(f"❌ 加载JSON失败: {e}")
        return {}


def extract_json_picked_values(json_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """从JSON数据中提取Picked值"""
    picked_data = []
    
    # 处理单页或多页数据
    pages_data = json_data if isinstance(json_data, list) else [json_data]
    
    for page_idx, page_info in enumerate(pages_data):
        items = page_info.get("Items", [])
        
        for item_idx, item in enumerate(items):
            line_no = item.get("Line#", {}).get("value", item_idx + 1)
            item_code = item.get("Item", {}).get("value", "")
            
            # 提取各种Picked值
            picked_whole_page = item.get("Picked", {}).get("value")
            picked_confidence = item.get("Picked", {}).get("confidence", 0)
            
            # 提取其他相关数据
            handwritten_qty = item.get("hand written qty", {}).get("value", "")
            
            picked_data.append({
                "Page": page_idx + 1,
                "Line#": line_no,
                "Item": item_code,
                "Picked_WholePage": picked_whole_page,
                "Picked_Confidence": picked_confidence,
                "Handwritten_Qty": handwritten_qty,
                "UOM": item.get("UOM", {}).get("value", ""),
                "Qty_Order": item.get("Qty Order", {}).get("value", 0)
            })
    
    return picked_data


def compare_data_sources(csv_path: str, json_path: str):
    """对比CSV和JSON数据源"""
    print("🔍 开始数据对比分析...")
    
    # 加载数据
    csv_data = load_csv_data(csv_path)
    json_data = load_json_data(json_path)
    
    if not csv_data or not json_data:
        print("❌ 数据加载失败，无法进行对比")
        return
    
    # 提取JSON中的Picked值
    json_picked_data = extract_json_picked_values(json_data)
    
    print("\n📊 数据概览:")
    print(f"CSV数据: {len(csv_data)} 行")
    print(f"JSON数据: {len(json_picked_data)} 行")
    
    # 按Line#合并数据进行对比
    if json_picked_data:
        print("\n🔍 详细对比分析:")
        
        # 检查Picked值差异
        differences = []
        
        # 创建JSON数据的查找字典
        json_lookup = {}
        for item in json_picked_data:
            key = f"{item['Page']}_{item['Line#']}_{item['Item']}"
            json_lookup[key] = item
        
        # 对比CSV和JSON数据
        for csv_row in csv_data:
            page = csv_row.get('Page', '')
            line = csv_row.get('Line#', '')
            item = csv_row.get('Item', '')
            key = f"{page}_{line}_{item}"
            
            if key in json_lookup:
                json_row = json_lookup[key]
                csv_picked = csv_row.get('AI_Picked', '')
                json_picked = json_row.get('Picked_WholePage', '')
                
                # 转换为数值进行比较
                try:
                    csv_val = float(csv_picked) if csv_picked and csv_picked != '' else 0
                    json_val = float(json_picked) if json_picked and json_picked != '' else 0
                    
                    if abs(csv_val - json_val) > 0.01:  # 允许小的浮点误差
                        differences.append({
                            "Page": page,
                            "Line#": line,
                            "Item": item,
                            "CSV_Picked": csv_picked,
                            "JSON_Picked": json_picked,
                            "Difference": csv_val - json_val,
                            "UOM": csv_row.get('UOM', ''),
                            "Handwritten_Qty": json_row.get('Handwritten_Qty', '')
                        })
                except (ValueError, TypeError):
                    if str(csv_picked) != str(json_picked):
                        differences.append({
                            "Page": page,
                            "Line#": line,
                            "Item": item,
                            "CSV_Picked": csv_picked,
                            "JSON_Picked": json_picked,
                            "Difference": "Type mismatch",
                            "UOM": csv_row.get('UOM', ''),
                            "Handwritten_Qty": json_row.get('Handwritten_Qty', '')
                        })
        
        if differences:
            print(f"\n⚠️ 发现 {len(differences)} 个数据差异:")
            print("\n差异详情:")
            for diff in differences:
                print(f"Page {diff['Page']}, Line {diff['Line#']}, Item {diff['Item']}:")
                print(f"  CSV Picked: {diff['CSV_Picked']}")
                print(f"  JSON Picked: {diff['JSON_Picked']}")
                print(f"  Difference: {diff['Difference']}")
                print(f"  UOM: {diff['UOM']}")
                print(f"  Handwritten Qty: {diff['Handwritten_Qty']}")
                print()
            
            # 保存差异报告
            diff_report_path = "reports/20251008/data_differences_report.csv"
            os.makedirs(os.path.dirname(diff_report_path), exist_ok=True)
            
            with open(diff_report_path, 'w', newline='', encoding='utf-8') as f:
                if differences:
                    fieldnames = differences[0].keys()
                    writer = csv.DictWriter(f, fieldnames=fieldnames)
                    writer.writeheader()
                    writer.writerows(differences)
            
            print(f"📄 差异报告已保存到: {diff_report_path}")
        else:
            print("\n✅ 未发现数据差异")
        
        # 显示样本数据
        print("\n📋 样本数据对比:")
        print("Page | Line# | Item     | CSV_Picked | JSON_Picked | UOM | Handwritten_Qty")
        print("-" * 80)
        
        for i, csv_row in enumerate(csv_data[:10]):  # 显示前10行
            page = csv_row.get('Page', '')
            line = csv_row.get('Line#', '')
            item = csv_row.get('Item', '')
            key = f"{page}_{line}_{item}"
            
            if key in json_lookup:
                json_row = json_lookup[key]
                csv_picked = csv_row.get('AI_Picked', '')
                json_picked = json_row.get('Picked_WholePage', '')
                uom = csv_row.get('UOM', '')
                handwritten = json_row.get('Handwritten_Qty', '')
                
                print(f"{str(page):4} | {str(line):5} | {str(item):8} | {str(csv_picked):10} | {str(json_picked):11} | {str(uom):3} | {str(handwritten)}")
    
    # 分析数据源特点
    print("\n🔍 数据源特点分析:")
    print("CSV数据来源: 直接读取Gemini JSON输出")
    print("网页数据来源: 数据库存储 + API转换处理")
    print("\n可能的差异原因:")
    print("1. 数据库存储时的数据转换")
    print("2. API层的数据处理逻辑")
    print("3. picked_overrides 和 handwritten_qty2 的使用")
    print("4. 数值清理和格式化")


def analyze_web_api_data_processing():
    """分析网页API数据处理逻辑"""
    print("\n🔍 网页API数据处理逻辑分析:")
    print("\n关键处理步骤:")
    print("1. 从数据库读取原始JSON数据")
    print("2. 提取 Picked.value (整页识别结果)")
    print("3. 应用 picked_overrides (裁剪图像OCR结果)")
    print("4. 应用 handwritten_qty2 (手写数量识别，用于UOM=CV)")
    print("5. 构建 selection 数组")
    print("6. 确定最终 picked 值")
    
    print("\n可能的差异点:")
    print("- picked_overrides 数组的使用")
    print("- handwritten_qty2 数组的使用")
    print("- 数值清理函数 _clean_numeric_value 的处理")
    print("- UOM 类型的特殊处理逻辑")


def main():
    """主函数"""
    print("🔍 TAWA数据源对比工具")
    print("=" * 50)
    
    # 指定要分析的文件
    csv_file = "reports/20251008/line_mapping_report_unknown_20251008_002955.csv"
    json_file = get_json_result_path("2820_001")
    
    print(f"CSV文件: {csv_file}")
    print(f"JSON文件: {json_file}")
    
    if not os.path.exists(csv_file):
        print(f"❌ CSV文件不存在: {csv_file}")
        return
    
    if not os.path.exists(json_file):
        print(f"❌ JSON文件不存在: {json_file}")
        return
    
    # 执行对比分析
    compare_data_sources(csv_file, json_file)
    
    # 分析API处理逻辑
    analyze_web_api_data_processing()
    
    print("\n✅ 分析完成")
    print("\n建议:")
    print("1. 检查数据库中的 picked_overrides 和 handwritten_qty2 数据")
    print("2. 验证 API 层的数值处理逻辑")
    print("3. 对比原始JSON与数据库存储的数据")


if __name__ == "__main__":
    main()
