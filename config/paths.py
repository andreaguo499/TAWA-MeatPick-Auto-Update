#!/usr/bin/env python3
"""
Path Configuration Management
集中管理所有文件路径配置，避免硬编码路径
"""

import os
from pathlib import Path
from datetime import datetime


class PathConfig:
    """路径配置管理类"""
    
    def __init__(self, base_dir: str = None):
        """
        初始化路径配置
        
        Args:
            base_dir: 项目根目录，默认为当前脚本所在目录
        """
        if base_dir is None:
            # 获取当前脚本所在目录作为项目根目录
            self.base_dir = Path(__file__).parent.parent.absolute()
        else:
            self.base_dir = Path(base_dir).absolute()
        
        # 确保base_dir存在
        self.base_dir.mkdir(parents=True, exist_ok=True)
    
    @property
    def input_pdfs_dir(self) -> Path:
        """输入PDF文件目录"""
        return self.base_dir / "input_pdfs"
    
    @property
    def processed_pdfs_dir(self) -> Path:
        """已处理PDF文件目录"""
        return self.input_pdfs_dir / "processed"
    
    @property
    def gemini_output_dir(self) -> Path:
        """Gemini输出目录"""
        return self.base_dir / "gemini_output"
    
    @property
    def reports_dir(self) -> Path:
        """报告输出目录"""
        return self.base_dir / "reports"
    
    @property
    def daily_reports_dir(self) -> Path:
        """按日期组织的报告目录"""
        today = datetime.now().strftime("%Y%m%d")
        return self.reports_dir / today
    
    @property
    def excel_output_dir(self) -> Path:
        """Excel文件输出目录"""
        return self.reports_dir / "excel_output"
    
    @property
    def models_dir(self) -> Path:
        """模型文件目录"""
        return self.base_dir / "models"
    
    def get_pdf_path(self, pdf_filename: str) -> Path:
        """获取PDF文件完整路径"""
        return self.processed_pdfs_dir / pdf_filename
    
    def get_json_result_path(self, pdf_name: str) -> Path:
        """获取JSON结果文件路径"""
        return self.gemini_output_dir / pdf_name / f"{pdf_name}_result.json"
    
    def get_report_paths(self, task_id: str, timestamp: str = None) -> dict:
        """获取报告文件路径"""
        if timestamp is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        report_dir = self.daily_reports_dir
        report_dir.mkdir(parents=True, exist_ok=True)
        
        return {
            "markdown": report_dir / f"line_mapping_report_{task_id}_{timestamp}.md",
            "csv": report_dir / f"line_mapping_report_{task_id}_{timestamp}.csv",
            "json": report_dir / f"line_mapping_data_{task_id}_{timestamp}.json",
            "excel": self.excel_output_dir / f"{timestamp}_{task_id}_v1.xlsx"
        }
    
    def ensure_directories(self):
        """确保所有必要的目录存在"""
        directories = [
            self.input_pdfs_dir,
            self.processed_pdfs_dir,
            self.gemini_output_dir,
            self.models_dir,
            self.reports_dir,
            self.daily_reports_dir,
            self.excel_output_dir
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
    
    def get_relative_path(self, absolute_path: Path) -> str:
        """获取相对于项目根目录的相对路径"""
        try:
            return str(absolute_path.relative_to(self.base_dir))
        except ValueError:
            return str(absolute_path)


# 创建全局配置实例
path_config = PathConfig()

# 便捷函数
def get_input_pdf_path(pdf_filename: str) -> str:
    """获取输入PDF文件的路径"""
    return str(path_config.get_pdf_path(pdf_filename))

def get_json_result_path(pdf_name: str) -> str:
    """获取JSON结果文件路径"""
    return str(path_config.get_json_result_path(pdf_name))

def get_report_paths(task_id: str, timestamp: str = None) -> dict:
    """获取报告文件路径"""
    paths = path_config.get_report_paths(task_id, timestamp)
    return {key: str(path) for key, path in paths.items()}

def ensure_all_directories():
    """确保所有必要的目录存在"""
    path_config.ensure_directories()

def get_excel_output_dir() -> str:
    """获取Excel输出目录"""
    return str(path_config.excel_output_dir)

def get_reports_dir() -> str:
    """获取报告目录"""
    return str(path_config.reports_dir)
