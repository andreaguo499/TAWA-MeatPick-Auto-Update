"""
Exception Report Generator

Generates comprehensive exception reports for Phase 3 catchweight processing,
including organic chicken residuals, meat shortages, and other exceptions.
"""

import pandas as pd
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows


class ExceptionReportGenerator:
    """Generates exception reports for catchweight processing"""
    
    def __init__(self, config_path: str = "config/config.yml"):
        """Initialize with configuration"""
        self.cfg = self._load_config(config_path)
        self.report_dir = self._get_report_directory()
        
    def _load_config(self, config_path: str) -> dict:
        """Load configuration"""
        try:
            import yaml
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except Exception:
            return {}
    
    def _get_report_directory(self) -> Path:
        """Get report directory based on memory rules"""
        today = datetime.now().strftime("%Y%m%d")
        return Path("D:/File/AI/pmo/code/reports") / today
    
    def generate_exception_report(self, 
                                 run_log_path: str,
                                 report_name: str = None) -> str:
        """
        Generate comprehensive exception report from run log
        
        Args:
            run_log_path: Path to run log CSV file
            report_name: Custom report name (optional)
            
        Returns:
            str: Path to generated report file
        """
        print("Generating Exception Report...")
        
        # Load run log data
        df = self._load_run_log(run_log_path)
        
        if df.empty:
            print("No data found in run log")
            return ""
        
        # Filter for Phase 3 exceptions
        phase3_df = df[df['phase'] == '3'].copy()
        exception_df = phase3_df[
            (phase3_df['code'].str.contains('EXCEPTION|SHORTAGE|RESIDUAL', case=False, na=False)) |
            (phase3_df['severity'] == 'HIGH') |
            (phase3_df['action'].str.contains('exception', case=False, na=False))
        ].copy()
        
        if exception_df.empty:
            print("No exceptions found in Phase 3 data")
            return ""
        
        # Generate report filename
        if not report_name:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            report_name = f"Exception_Report_{timestamp}.xlsx"
        
        report_path = self.report_dir / report_name
        
        # Create report directory
        self.report_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate Excel report with multiple sheets
        with pd.ExcelWriter(report_path, engine='openpyxl') as writer:
            # Main exception summary
            self._create_exception_summary_sheet(writer, exception_df)
            
            # Organic chicken residuals
            self._create_organic_chicken_sheet(writer, exception_df)
            
            # Meat shortages
            self._create_meat_shortage_sheet(writer, exception_df)
            
            # Handwritten exceeds printed
            self._create_handwritten_exceeds_sheet(writer, exception_df)
            
            # All Phase 3 activities
            self._create_phase3_activities_sheet(writer, phase3_df)
            
            # Material location issues
            self._create_material_location_sheet(writer, phase3_df)
        
        print(f"Exception report generated: {report_path}")
        return str(report_path)
    
    def _load_run_log(self, run_log_path: str) -> pd.DataFrame:
        """Load run log data"""
        try:
            df = pd.read_csv(run_log_path)
            return df
        except Exception as e:
            print(f"Error loading run log: {e}")
            return pd.DataFrame()
    
    def _create_exception_summary_sheet(self, writer, exception_df: pd.DataFrame):
        """Create exception summary sheet"""
        
        # Group exceptions by type
        summary_data = []
        
        # Count by exception type
        exception_counts = exception_df['code'].value_counts()
        
        for code, count in exception_counts.items():
            summary_data.append({
                'Exception_Type': code,
                'Count': count,
                'Severity': exception_df[exception_df['code'] == code]['severity'].iloc[0] if not exception_df[exception_df['code'] == code].empty else 'UNKNOWN',
                'Description': self._get_exception_description(code)
            })
        
        # Count by material
        material_counts = exception_df['material'].value_counts()
        material_summary = []
        
        for material, count in material_counts.head(10).items():  # Top 10 materials
            material_summary.append({
                'Material': material,
                'Exception_Count': count,
                'OB_Count': exception_df[exception_df['material'] == material]['ob'].nunique()
            })
        
        # Create summary DataFrame
        summary_df = pd.DataFrame(summary_data)
        material_df = pd.DataFrame(material_summary)
        
        # Write to Excel
        summary_df.to_excel(writer, sheet_name='Exception_Summary', index=False)
        material_df.to_excel(writer, sheet_name='Material_Summary', index=False)
        
        # Style the sheets
        self._style_exception_summary_sheet(writer, summary_df, material_df)
    
    def _create_organic_chicken_sheet(self, writer, exception_df: pd.DataFrame):
        """Create organic chicken residuals sheet"""
        
        organic_df = exception_df[
            (exception_df['material'].str.contains('ORGANIC|CHICKEN', case=False, na=False)) |
            (exception_df['code'].str.contains('ORGANIC|RESIDUAL', case=False, na=False))
        ].copy()
        
        if not organic_df.empty:
            # Add calculated columns
            organic_df['Residual_Qty'] = organic_df.apply(
                lambda row: self._extract_residual_qty(row), axis=1
            )
            
            # Select relevant columns
            columns = ['timestamp', 'ob', 'material', 'order_qty', 'picked_qty', 
                      'Residual_Qty', 'code', 'message', 'reason']
            
            organic_clean = organic_df[columns].copy()
            organic_clean.to_excel(writer, sheet_name='Organic_Chicken', index=False)
            
            # Style the sheet
            self._style_organic_chicken_sheet(writer, organic_clean)
    
    def _create_meat_shortage_sheet(self, writer, exception_df: pd.DataFrame):
        """Create meat shortage sheet"""
        
        meat_df = exception_df[
            (exception_df['code'].str.contains('SHORTAGE', case=False, na=False)) |
            (exception_df['material'].str.contains('BEEF|PORK|CHICKEN|LAMB|TURKEY|MEAT', case=False, na=False))
        ].copy()
        
        if not meat_df.empty:
            # Add shortage analysis
            meat_df['Shortage_Qty'] = meat_df.apply(
                lambda row: self._calculate_shortage_qty(row), axis=1
            )
            
            # Select relevant columns
            columns = ['timestamp', 'ob', 'to', 'material', 'order_qty', 'picked_qty',
                      'Shortage_Qty', 'code', 'message', 'reason']
            
            meat_clean = meat_df[columns].copy()
            meat_clean.to_excel(writer, sheet_name='Meat_Shortage', index=False)
            
            # Style the sheet
            self._style_meat_shortage_sheet(writer, meat_clean)
    
    def _create_handwritten_exceeds_sheet(self, writer, exception_df: pd.DataFrame):
        """Create handwritten exceeds printed sheet"""
        
        exceeds_df = exception_df[
            exception_df['code'].str.contains('HANDWRITTEN_EXCEEDS|EXCEEDS', case=False, na=False)
        ].copy()
        
        if not exceeds_df.empty:
            # Add difference calculation
            exceeds_df['Difference'] = exceeds_df['picked_qty'] - exceeds_df['order_qty']
            exceeds_df['Excess_Percentage'] = (exceeds_df['Difference'] / exceeds_df['order_qty'] * 100).round(2)
            
            # Select relevant columns
            columns = ['timestamp', 'ob', 'to', 'material', 'order_qty', 'picked_qty',
                      'Difference', 'Excess_Percentage', 'uom', 'code', 'message']
            
            exceeds_clean = exceeds_df[columns].copy()
            exceeds_clean.to_excel(writer, sheet_name='Handwritten_Exceeds', index=False)
            
            # Style the sheet
            self._style_handwritten_exceeds_sheet(writer, exceeds_clean)
    
    def _create_phase3_activities_sheet(self, writer, phase3_df: pd.DataFrame):
        """Create all Phase 3 activities sheet"""
        
        # Select relevant columns
        columns = ['timestamp', 'ob', 'to', 'material', 'order_qty', 'picked_qty',
                  'action', 'code', 'severity', 'success', 'message', 'reason']
        
        activities_clean = phase3_df[columns].copy()
        activities_clean.to_excel(writer, sheet_name='Phase3_Activities', index=False)
        
        # Style the sheet
        self._style_phase3_activities_sheet(writer, activities_clean)
    
    def _create_material_location_sheet(self, writer, phase3_df: pd.DataFrame):
        """Create material location issues sheet"""
        
        location_df = phase3_df[
            (phase3_df['action'] == 'locate_material') &
            (phase3_df['success'] == False)
        ].copy()
        
        if not location_df.empty:
            # Select relevant columns
            columns = ['timestamp', 'ob', 'material', 'code', 'message', 'severity']
            
            location_clean = location_df[columns].copy()
            location_clean.to_excel(writer, sheet_name='Material_Location_Issues', index=False)
            
            # Style the sheet
            self._style_material_location_sheet(writer, location_clean)
    
    def _extract_residual_qty(self, row) -> float:
        """Extract residual quantity from row data"""
        try:
            if pd.notna(row.get('reason')) and 'residual' in str(row['reason']).lower():
                # Try to extract number from reason field
                import re
                numbers = re.findall(r'\d+\.?\d*', str(row['reason']))
                if numbers:
                    return float(numbers[0])
            
            # Calculate from order_qty and picked_qty
            order_qty = float(row.get('order_qty', 0))
            picked_qty = float(row.get('picked_qty', 0))
            return max(0, order_qty - picked_qty)
        except:
            return 0.0
    
    def _calculate_shortage_qty(self, row) -> float:
        """Calculate shortage quantity"""
        try:
            order_qty = float(row.get('order_qty', 0))
            picked_qty = float(row.get('picked_qty', 0))
            return max(0, order_qty - picked_qty)
        except:
            return 0.0
    
    def _get_exception_description(self, code: str) -> str:
        """Get description for exception code"""
        descriptions = {
            'HANDWRITTEN_EXCEEDS_PRINTED': 'Handwritten quantity exceeds printed quantity',
            'ORGANIC_CHICKEN_RESIDUAL': 'Organic chicken picked less than system - residual flagged',
            'MEAT_SHORTAGE': 'Meat material shortage detected',
            'MATERIAL_NOT_FOUND': 'Material not found in outbound delivery',
            'INSUFFICIENT_STOCK': 'Insufficient stock available',
            'AUTH_NOT_AUTHORIZED': 'Authorization error',
            'UI_CONTROL_NOT_FOUND': 'SAP UI control not found'
        }
        return descriptions.get(code, 'Unknown exception type')
    
    def _style_exception_summary_sheet(self, writer, summary_df: pd.DataFrame, material_df: pd.DataFrame):
        """Style exception summary sheets"""
        workbook = writer.book
        
        # Style Exception Summary sheet
        ws = workbook['Exception_Summary']
        self._apply_header_style(ws)
        
        # Style Material Summary sheet
        ws = workbook['Material_Summary']
        self._apply_header_style(ws)
    
    def _style_organic_chicken_sheet(self, writer, df: pd.DataFrame):
        """Style organic chicken sheet"""
        workbook = writer.book
        ws = workbook['Organic_Chicken']
        self._apply_header_style(ws)
        
        # Highlight residual quantities
        for row in range(2, len(df) + 2):
            residual_cell = ws[f'F{row}']
            if residual_cell.value and float(residual_cell.value) > 0:
                residual_cell.fill = PatternFill(start_color='FFE6E6', end_color='FFE6E6', fill_type='solid')
    
    def _style_meat_shortage_sheet(self, writer, df: pd.DataFrame):
        """Style meat shortage sheet"""
        workbook = writer.book
        ws = workbook['Meat_Shortage']
        self._apply_header_style(ws)
        
        # Highlight shortage quantities
        for row in range(2, len(df) + 2):
            shortage_cell = ws[f'G{row}']
            if shortage_cell.value and float(shortage_cell.value) > 0:
                shortage_cell.fill = PatternFill(start_color='FFCCCC', end_color='FFCCCC', fill_type='solid')
    
    def _style_handwritten_exceeds_sheet(self, writer, df: pd.DataFrame):
        """Style handwritten exceeds sheet"""
        workbook = writer.book
        ws = workbook['Handwritten_Exceeds']
        self._apply_header_style(ws)
        
        # Highlight excess percentages
        for row in range(2, len(df) + 2):
            excess_cell = ws[f'H{row}']
            if excess_cell.value and float(excess_cell.value) > 0:
                excess_cell.fill = PatternFill(start_color='FFFFCC', end_color='FFFFCC', fill_type='solid')
    
    def _style_phase3_activities_sheet(self, writer, df: pd.DataFrame):
        """Style Phase 3 activities sheet"""
        workbook = writer.book
        ws = workbook['Phase3_Activities']
        self._apply_header_style(ws)
        
        # Color code by severity
        for row in range(2, len(df) + 2):
            severity_cell = ws[f'I{row}']
            if severity_cell.value:
                if severity_cell.value == 'HIGH':
                    severity_cell.fill = PatternFill(start_color='FFCCCC', end_color='FFCCCC', fill_type='solid')
                elif severity_cell.value == 'WARNING':
                    severity_cell.fill = PatternFill(start_color='FFFFCC', end_color='FFFFCC', fill_type='solid')
    
    def _style_material_location_sheet(self, writer, df: pd.DataFrame):
        """Style material location sheet"""
        workbook = writer.book
        ws = workbook['Material_Location_Issues']
        self._apply_header_style(ws)
    
    def _apply_header_style(self, worksheet):
        """Apply header styling to worksheet"""
        header_font = Font(bold=True, color='FFFFFF')
        header_fill = PatternFill(start_color='366092', end_color='366092', fill_type='solid')
        header_alignment = Alignment(horizontal='center', vertical='center')
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        # Apply to header row
        for cell in worksheet[1]:
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = border
        
        # Auto-adjust column widths
        for column in worksheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            worksheet.column_dimensions[column_letter].width = adjusted_width


def generate_exception_report_from_log(run_log_path: str, report_name: str = None) -> str:
    """
    Convenience function to generate exception report from run log
    
    Args:
        run_log_path: Path to run log CSV file
        report_name: Custom report name (optional)
        
    Returns:
        str: Path to generated report file
    """
    generator = ExceptionReportGenerator()
    return generator.generate_exception_report(run_log_path, report_name)


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python exception_report_generator.py <run_log_path> [report_name]")
        sys.exit(1)
    
    run_log_path = sys.argv[1]
    report_name = sys.argv[2] if len(sys.argv) > 2 else None
    
    report_path = generate_exception_report_from_log(run_log_path, report_name)
    if report_path:
        print(f"Exception report generated: {report_path}")
    else:
        print("Failed to generate exception report")
