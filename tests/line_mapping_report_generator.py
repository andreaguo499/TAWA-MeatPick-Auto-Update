#!/usr/bin/env python3
"""
Line# Mapping Report Generator
生成按照Line#进行映射排列的报告，包括AI识别出来的数字以及截图信息
"""

import json
import os
import base64
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path
import csv
from config.paths import get_input_pdf_path


class LineMappingReportGenerator:
    """Line#映射报告生成器"""
    
    def __init__(self):
        self.collection = None
        # 暂时不使用数据库连接，直接从JSON文件读取数据
    
    def get_task_by_pdf_path(self, pdf_path: str) -> Optional[Dict[str, Any]]:
        """根据PDF路径获取任务数据"""
        try:
            doc = self.collection.find_one({"rawdata.pdf_path": pdf_path})
            return doc
        except Exception as e:
            logger.error(f"Error fetching task by PDF path {pdf_path}: {e}")
            return None
    
    def get_task_by_id(self, task_id: str) -> Optional[Dict[str, Any]]:
        """根据任务ID获取任务数据"""
        try:
            doc = self.collection.find_one({"_id": ObjectId(task_id)})
            return doc
        except Exception as e:
            logger.error(f"Error fetching task by ID {task_id}: {e}")
            return None
    
    def extract_line_mapping_data(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """从任务数据中提取Line#映射数据"""
        try:
            rawdata = task_data.get("rawdata", {})
            extracted_data = rawdata.get("extracted_data", [])
            
            if not extracted_data:
                logger.warning("No extracted data found in task")
                return {}
            
            # 处理多页数据
            pages_data = []
            for page_index, page_info in enumerate(extracted_data):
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
                for item in items:
                    line_no = item.get("Line#", {}).get("value")
                    if line_no is not None:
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
                        for bbox in picked_crops_bboxes:
                            if bbox.get("line_number") == line_no:
                                crop_id = bbox.get("crop_id", "")
                                bbox_y = bbox.get("bbox_y", 0)
                                
                                # 查找对应的图像路径
                                crop_path = None
                                for i, path_bbox in enumerate(picked_crops_bboxes):
                                    if path_bbox.get("crop_id") == crop_id and i < len(picked_crop_paths):
                                        crop_path = picked_crop_paths[i]
                                        break
                                
                                line_mapping["Image_Info"] = {
                                    "Crop_ID": crop_id,
                                    "Bbox_Y": bbox_y,
                                    "Image_Path": crop_path,
                                    "Image_Available": os.path.exists(crop_path) if crop_path else False
                                }
                                
                                # 如果图像存在，读取并转换为base64
                                if crop_path and os.path.exists(crop_path):
                                    try:
                                        with open(crop_path, "rb") as img_file:
                                            img_bytes = img_file.read()
                                            img_base64 = base64.b64encode(img_bytes).decode()
                                            line_mapping["Image_Info"]["Image_Base64"] = f"data:image/png;base64,{img_base64}"
                                    except Exception as e:
                                        logger.error(f"Error reading image {crop_path}: {e}")
                                break
                        
                        line_mappings.append(line_mapping)
                
                # 按Line#排序
                line_mappings.sort(key=lambda x: x["Line#"])
                page_data["line_mappings"] = line_mappings
                pages_data.append(page_data)
            
            return {
                "task_id": str(task_data.get("_id", "")),
                "pdf_path": rawdata.get("pdf_path", ""),
                "filename": os.path.basename(rawdata.get("pdf_path", "")),
                "created_at": task_data.get("created_at", ""),
                "pages_data": pages_data,
                "total_pages": len(pages_data)
            }
            
        except Exception as e:
            logger.error(f"Error extracting line mapping data: {e}")
            return {}
    
    def generate_markdown_report(self, mapping_data: Dict[str, Any]) -> str:
        """生成Markdown格式的报告"""
        if not mapping_data:
            return "# Line# Mapping Report\n\nNo data available.\n"
        
        report_lines = []
        report_lines.append("# Line# Mapping Report")
        report_lines.append("")
        report_lines.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append(f"**Task ID:** {mapping_data.get('task_id', 'N/A')}")
        report_lines.append(f"**PDF File:** {mapping_data.get('filename', 'N/A')}")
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
    
    def generate_csv_report(self, mapping_data: Dict[str, Any]) -> List[Dict[str, Any]]:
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
    
    def save_report(self, mapping_data: Dict[str, Any], output_dir: str = None) -> Dict[str, str]:
        """保存报告到指定目录"""
        if output_dir is None:
            # 使用TAWA-main文件夹内的reports目录
            today = datetime.now().strftime("%Y%m%d")
            output_dir = f"reports\\{today}"
        
        # 创建输出目录
        os.makedirs(output_dir, exist_ok=True)
        
        # 生成文件名
        task_id = mapping_data.get("task_id", "unknown")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        markdown_file = os.path.join(output_dir, f"line_mapping_report_{task_id}_{timestamp}.md")
        csv_file = os.path.join(output_dir, f"line_mapping_report_{task_id}_{timestamp}.csv")
        json_file = os.path.join(output_dir, f"line_mapping_data_{task_id}_{timestamp}.json")
        
        saved_files = {}
        
        try:
            # 保存Markdown报告
            markdown_content = self.generate_markdown_report(mapping_data)
            with open(markdown_file, "w", encoding="utf-8") as f:
                f.write(markdown_content)
            saved_files["markdown"] = markdown_file
            logger.info(f"Markdown report saved to: {markdown_file}")
            
            # 保存CSV报告
            csv_data = self.generate_csv_report(mapping_data)
            if csv_data:
                with open(csv_file, "w", newline="", encoding="utf-8") as f:
                    fieldnames = csv_data[0].keys()
                    writer = csv.DictWriter(f, fieldnames=fieldnames)
                    writer.writeheader()
                    writer.writerows(csv_data)
                saved_files["csv"] = csv_file
                logger.info(f"CSV report saved to: {csv_file}")
            
            # 保存JSON数据
            with open(json_file, "w", encoding="utf-8") as f:
                json.dump(mapping_data, f, ensure_ascii=False, indent=2, default=str)
            saved_files["json"] = json_file
            logger.info(f"JSON data saved to: {json_file}")
            
        except Exception as e:
            logger.error(f"Error saving reports: {e}")
        
        return saved_files
    
    def process_pdf_file(self, pdf_path: str, output_dir: str = None) -> Dict[str, str]:
        """处理指定的PDF文件并生成Line#映射报告"""
        logger.info(f"Processing PDF file: {pdf_path}")
        
        # 获取任务数据
        task_data = self.get_task_by_pdf_path(pdf_path)
        if not task_data:
            logger.error(f"No task data found for PDF: {pdf_path}")
            return {}
        
        # 提取Line#映射数据
        mapping_data = self.extract_line_mapping_data(task_data)
        if not mapping_data:
            logger.error("Failed to extract line mapping data")
            return {}
        
        # 保存报告
        saved_files = self.save_report(mapping_data, output_dir)
        
        logger.info(f"Line mapping report generated for {pdf_path}")
        return saved_files


def main():
    """主函数 - 处理示例PDF文件"""
    generator = LineMappingReportGenerator()
    
    # 处理指定的PDF文件
    pdf_path = get_input_pdf_path("2820_001.pdf")
    
    if not os.path.exists(pdf_path):
        logger.error(f"PDF file not found: {pdf_path}")
        return
    
    # 生成报告
    saved_files = generator.process_pdf_file(pdf_path)
    
    if saved_files:
        print("✅ Line# Mapping Report Generated Successfully!")
        print("\nSaved Files:")
        for file_type, file_path in saved_files.items():
            print(f"  {file_type.upper()}: {file_path}")
    else:
        print("❌ Failed to generate Line# Mapping Report")


if __name__ == "__main__":
    main()
