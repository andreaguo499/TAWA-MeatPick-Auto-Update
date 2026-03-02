#!/usr/bin/env python3
"""
Simple Line# Mapping Report Generator
生成按照Line#进行映射排列的报告，包括AI识别出来的数字以及截图信息
"""

import json
import os
from datetime import datetime
from typing import List, Dict, Any, Optional
import csv
from config.paths import get_json_result_path, get_report_paths, ensure_all_directories


def load_json_data(json_file_path: str) -> Dict[str, Any]:
    """从JSON文件加载数据"""
    try:
        with open(json_file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading JSON file {json_file_path}: {e}")
        return {}


def extract_line_mapping_from_json(json_data: Any) -> Dict[str, Any]:
    """从JSON数据中提取Line#映射信息"""
    if not json_data:
        return {}
    
    # 处理多页数据（JSON文件可能是数组或单个对象）
    pages_data = []
    
    # 检查是否是数组
    if isinstance(json_data, list):
        pages_list = json_data
    else:
        pages_list = [json_data]  # 单个对象转换为数组
    
    for page_index, page_info in enumerate(pages_list):
        page_data = {
            "page_number": page_index + 1,
            "page_info": page_info,
            "line_mappings": []
        }
        
        # 提取页面基本信息
        page_data["TO"] = page_info.get("TO", {}).get("value", "")
        page_data["OB"] = page_info.get("OB", {}).get("value", "")
        page_data["Ship_To"] = page_info.get("Ship To", {}).get("value", "")
        
        # 处理Items数据，按Line#排序
        items = page_info.get("Items", [])
        
        # 提取Line#信息并排序
        line_mappings = []
        for item_index, item in enumerate(items):
            line_no = item.get("Line#", {}).get("value")
            if line_no is None:
                # 如果没有Line#，使用索引+1作为行号
                line_no = item_index + 1
            
            line_mapping = {
                "Line#": line_no,
                "Item": item.get("Item", {}).get("value", ""),
                "UOM": item.get("UOM", {}).get("value", ""),
                "Qty_Order": item.get("Qty Order", {}).get("value", 0),
                "Picked": item.get("Picked", {}).get("value", 0),
                "Picked_Confidence": item.get("Picked", {}).get("confidence", 0),
                "Handwritten_Qty": item.get("hand written qty", {}).get("value", ""),
                "AI_Recognized_Numbers": {
                    "Picked_Value": item.get("Picked", {}).get("value", 0),
                    "Confidence": item.get("Picked", {}).get("confidence", 0)
                }
            }
            
            # 添加手写图像信息（如果有）
            picked_crops_bboxes = page_info.get("picked_crops_bboxes", [])
            picked_crop_paths = page_info.get("picked_crop_paths", [])
            
            # 查找对应的图像
            for i, bbox in enumerate(picked_crops_bboxes):
                if bbox.get("line_number") == line_no or i == item_index:
                    crop_id = bbox.get("crop_id", "")
                    bbox_y = bbox.get("bbox_y", 0)
                    
                    # 获取对应的图像路径
                    crop_path = picked_crop_paths[i] if i < len(picked_crop_paths) else None
                    
                    line_mapping["Image_Info"] = {
                        "Crop_ID": crop_id,
                        "Bbox_Y": bbox_y,
                        "Image_Path": crop_path,
                        "Image_Available": os.path.exists(crop_path) if crop_path else False
                    }
                    break
            
            # 如果没有找到图像信息，创建默认的
            if "Image_Info" not in line_mapping:
                line_mapping["Image_Info"] = {
                    "Crop_ID": f"page{page_index + 1}_row{item_index + 1}",
                    "Bbox_Y": 0,
                    "Image_Path": "",
                    "Image_Available": False
                }
            
            line_mappings.append(line_mapping)
        
        # 按Line#排序
        line_mappings.sort(key=lambda x: x["Line#"])
        page_data["line_mappings"] = line_mappings
        pages_data.append(page_data)
    
    return {
        "filename": "extracted_data",
        "created_at": datetime.now().isoformat(),
        "pages_data": pages_data,
        "total_pages": len(pages_data)
    }


def generate_markdown_report(mapping_data: Dict[str, Any]) -> str:
    """生成Markdown格式的报告"""
    if not mapping_data:
        return "# Line# Mapping Report\n\nNo data available.\n"
    
    report_lines = []
    report_lines.append("# Line# Mapping Report")
    report_lines.append("")
    report_lines.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report_lines.append(f"**Source:** {mapping_data.get('filename', 'N/A')}")
    report_lines.append(f"**Total Pages:** {mapping_data.get('total_pages', 0)}")
    report_lines.append("")
    
    # 处理每一页的数据
    for page_data in mapping_data.get("pages_data", []):
        page_num = page_data["page_number"]
        report_lines.append(f"## Page {page_num}")
        report_lines.append("")
        
        # 页面基本信息
        report_lines.append("### Page Information")
        report_lines.append(f"- **TO:** {page_data.get('TO', 'N/A')}")
        report_lines.append(f"- **OB:** {page_data.get('OB', 'N/A')}")
        report_lines.append(f"- **Ship To:** {page_data.get('Ship_To', 'N/A')}")
        report_lines.append("")
        
        # Line#映射表
        report_lines.append("### Line# Mapping")
        report_lines.append("")
        report_lines.append("| Line# | Item | UOM | Qty Order | AI Picked | Confidence | Handwritten | Image Available |")
        report_lines.append("|-------|------|-----|-----------|-----------|------------|-------------|-----------------|")
        
        line_mappings = page_data.get("line_mappings", [])
        for mapping in line_mappings:
            line_no = mapping.get("Line#", "")
            item = mapping.get("Item", "")
            uom = mapping.get("UOM", "")
            qty_order = mapping.get("Qty_Order", 0)
            picked = mapping.get("Picked", 0)
            confidence = mapping.get("Picked_Confidence", 0)
            handwritten = mapping.get("Handwritten_Qty", "")
            
            image_info = mapping.get("Image_Info", {})
            image_available = "✅" if image_info.get("Image_Available", False) else "❌"
            
            report_lines.append(f"| {line_no} | {item} | {uom} | {qty_order} | {picked} | {confidence:.2f} | {handwritten} | {image_available} |")
        
        report_lines.append("")
        
        # AI识别详情
        report_lines.append("### AI Recognition Details")
        report_lines.append("")
        for mapping in line_mappings:
            line_no = mapping.get("Line#", "")
            ai_info = mapping.get("AI_Recognized_Numbers", {})
            image_info = mapping.get("Image_Info", {})
            
            report_lines.append(f"**Line {line_no}:**")
            report_lines.append(f"- AI Picked Value: {ai_info.get('Picked_Value', 0)}")
            report_lines.append(f"- Confidence Score: {ai_info.get('Confidence', 0):.2f}")
            
            if image_info.get("Image_Available", False):
                report_lines.append(f"- Image Crop ID: {image_info.get('Crop_ID', 'N/A')}")
                report_lines.append(f"- Image Position (Y): {image_info.get('Bbox_Y', 0)}")
                report_lines.append(f"- Image Path: {image_info.get('Image_Path', 'N/A')}")
            
            report_lines.append("")
    
    return "\n".join(report_lines)


def generate_csv_report(mapping_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """生成CSV格式的报告数据"""
    if not mapping_data:
        return []
    
    rows = []
    
    for page_data in mapping_data.get("pages_data", []):
        page_num = page_data["page_number"]
        to = page_data.get("TO", "")
        ob = page_data.get("OB", "")
        ship_to = page_data.get("Ship_To", "")
        
        for mapping in page_data.get("line_mappings", []):
            image_info = mapping.get("Image_Info", {})
            
            row = {
                "Page": page_num,
                "TO": to,
                "OB": ob,
                "Ship_To": ship_to,
                "Line#": mapping.get("Line#", ""),
                "Item": mapping.get("Item", ""),
                "UOM": mapping.get("UOM", ""),
                "Qty_Order": mapping.get("Qty_Order", 0),
                "AI_Picked": mapping.get("Picked", 0),
                "Confidence": mapping.get("Picked_Confidence", 0),
                "Handwritten_Qty": mapping.get("Handwritten_Qty", ""),
                "Image_Available": image_info.get("Image_Available", False),
                "Crop_ID": image_info.get("Crop_ID", ""),
                "Bbox_Y": image_info.get("Bbox_Y", 0),
                "Image_Path": image_info.get("Image_Path", "")
            }
            rows.append(row)
    
    return rows


def save_reports(mapping_data: Dict[str, Any], output_dir: str = None) -> Dict[str, str]:
    """保存报告到指定目录"""
    # 确保所有必要的目录存在
    ensure_all_directories()
    
    # 获取报告文件路径
    task_id = mapping_data.get("task_id", "unknown")
    report_paths = get_report_paths(task_id)
    
    # 如果指定了输出目录，使用指定目录
    if output_dir:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        os.makedirs(output_dir, exist_ok=True)
        markdown_file = os.path.join(output_dir, f"line_mapping_report_{timestamp}.md")
        csv_file = os.path.join(output_dir, f"line_mapping_report_{timestamp}.csv")
        json_file = os.path.join(output_dir, f"line_mapping_data_{timestamp}.json")
    else:
        # 使用配置的路径
        markdown_file = report_paths["markdown"]
        csv_file = report_paths["csv"]
        json_file = report_paths["json"]
    
    saved_files = {}
    
    try:
        # 保存Markdown报告
        markdown_content = generate_markdown_report(mapping_data)
        with open(markdown_file, "w", encoding="utf-8") as f:
            f.write(markdown_content)
        saved_files["markdown"] = markdown_file
        print(f"Markdown report saved to: {markdown_file}")
        
        # 保存CSV报告
        csv_data = generate_csv_report(mapping_data)
        if csv_data:
            with open(csv_file, "w", newline="", encoding="utf-8") as f:
                fieldnames = csv_data[0].keys()
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(csv_data)
            saved_files["csv"] = csv_file
            print(f"CSV report saved to: {csv_file}")
        
        # 保存JSON数据
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(mapping_data, f, ensure_ascii=False, indent=2, default=str)
        saved_files["json"] = json_file
        print(f"JSON data saved to: {json_file}")
        
    except Exception as e:
        print(f"Error saving reports: {e}")
    
    return saved_files


def process_json_file(json_file_path: str, output_dir: str = None) -> Dict[str, str]:
    """处理指定的JSON文件并生成Line#映射报告"""
    print(f"Processing JSON file: {json_file_path}")
    
    # 加载JSON数据
    json_data = load_json_data(json_file_path)
    if not json_data:
        print(f"No data found in JSON file: {json_file_path}")
        return {}
    
    # 提取Line#映射数据
    mapping_data = extract_line_mapping_from_json(json_data)
    if not mapping_data:
        print("Failed to extract line mapping data")
        return {}
    
    # 保存报告
    saved_files = save_reports(mapping_data, output_dir)
    
    print(f"Line mapping report generated for {json_file_path}")
    return saved_files


def main():
    """主函数 - 处理指定的PDF文件2820_001.pdf"""
    # 指定要处理的PDF文件对应的JSON文件
    target_pdf = "2820_001"
    json_file = get_json_result_path(target_pdf)
    
    if not os.path.exists(json_file):
        print(f"JSON file not found: {json_file}")
        print("Available JSON files:")
        # 查找所有可用的JSON文件
        gemini_output_dir = "gemini_output"
        if os.path.exists(gemini_output_dir):
            for root, dirs, files in os.walk(gemini_output_dir):
                for file in files:
                    if file.endswith("_result.json"):
                        print(f"  - {os.path.join(root, file)}")
        return
    
    print(f"Processing JSON file for PDF: {target_pdf}")
    print(f"JSON file: {json_file}")
    
    # 生成报告
    saved_files = process_json_file(json_file)
    
    if saved_files:
        print("\n✅ Line# Mapping Report Generated Successfully!")
        print(f"📄 Processed PDF: {target_pdf}.pdf")
        print("\nSaved Files:")
        for file_type, file_path in saved_files.items():
            print(f"  {file_type.upper()}: {file_path}")
    else:
        print("❌ Failed to generate Line# Mapping Report")


if __name__ == "__main__":
    main()
