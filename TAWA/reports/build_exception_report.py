import pandas as pd
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List
import json

def build_exception_report(run_log_path: str, output_path: str = None) -> str:
    """
    从 run_log.csv 生成异常报表
    
    Args:
        run_log_path: 运行日志文件路径
        output_path: 输出文件路径，如果为None则自动生成
        
    Returns:
        str: 生成的报表文件路径
    """
    if not Path(run_log_path).exists():
        print(f"[ERROR] Run log file not found: {run_log_path}")
        return ""
    
    # 读取运行日志
    df = pd.read_csv(run_log_path)
    
    # 筛选异常记录
    exception_df = df[
        (df['severity'].isin(['HIGH', 'ERROR'])) | 
        (df['code'].isin(['AUTH_NOT_AUTHORIZED', 'UI_CONTROL_NOT_FOUND', 'SYSTEM_ERROR']))
    ].copy()
    
    if exception_df.empty:
        print("[INFO] No exceptions found in run log")
        return ""
    
    # 生成输出文件路径
    if output_path is None:
        today = datetime.now().strftime("%Y%m%d")
        output_path = f"reports/Exception_Report_{today}.xlsx"
    
    # 确保输出目录存在
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    # 创建Excel报表
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        # 异常汇总
        exception_df.to_excel(writer, sheet_name='Exceptions', index=False)
        
        # 按错误代码分组统计
        error_summary = exception_df.groupby(['code', 'severity']).size().reset_index(name='count')
        error_summary.to_excel(writer, sheet_name='Error_Summary', index=False)
        
        # 按时间分组统计
        exception_df['date'] = pd.to_datetime(exception_df['timestamp']).dt.date
        daily_summary = exception_df.groupby(['date', 'code']).size().reset_index(name='count')
        daily_summary.to_excel(writer, sheet_name='Daily_Summary', index=False)
    
    print(f"[SUCCESS] Exception report generated: {output_path}")
    print(f"[INFO] Found {len(exception_df)} exception records")
    
    return output_path

def analyze_run_log(run_log_path: str) -> Dict[str, Any]:
    """
    分析运行日志，生成统计信息
    
    Args:
        run_log_path: 运行日志文件路径
        
    Returns:
        dict: 分析结果
    """
    if not Path(run_log_path).exists():
        return {"error": "Run log file not found"}
    
    df = pd.read_csv(run_log_path)
    
    analysis = {
        "total_records": len(df),
        "success_count": len(df[df['severity'] == 'INFO']),
        "warning_count": len(df[df['severity'] == 'WARNING']),
        "error_count": len(df[df['severity'].isin(['HIGH', 'ERROR'])]),
        "unique_tos": df['to'].nunique(),
        "unique_materials": df['material'].nunique(),
        "action_summary": df['action'].value_counts().to_dict(),
        "code_summary": df['code'].value_counts().to_dict(),
        "severity_summary": df['severity'].value_counts().to_dict(),
        "avg_duration_ms": df['duration_ms'].mean() if 'duration_ms' in df.columns else 0,
        "total_duration_ms": df['duration_ms'].sum() if 'duration_ms' in df.columns else 0
    }
    
    return analysis

def generate_summary_report(run_log_path: str, output_path: str = None) -> str:
    """
    生成汇总报表
    
    Args:
        run_log_path: 运行日志文件路径
        output_path: 输出文件路径
        
    Returns:
        str: 生成的报表文件路径
    """
    analysis = analyze_run_log(run_log_path)
    
    if "error" in analysis:
        print(f"[ERROR] {analysis['error']}")
        return ""
    
    # 生成输出文件路径
    if output_path is None:
        today = datetime.now().strftime("%Y%m%d")
        output_path = f"reports/Summary_Report_{today}.json"
    
    # 确保输出目录存在
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    # 保存分析结果
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(analysis, f, ensure_ascii=False, indent=2)
    
    print(f"[SUCCESS] Summary report generated: {output_path}")
    print(f"[INFO] Total records: {analysis['total_records']}")
    print(f"[INFO] Success: {analysis['success_count']}, Warnings: {analysis['warning_count']}, Errors: {analysis['error_count']}")
    
    return output_path

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python build_exception_report.py <run_log_path> [output_path]")
        sys.exit(1)
    
    run_log_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else None
    
    # 生成异常报表
    exception_report = build_exception_report(run_log_path, output_path)
    
    # 生成汇总报表
    summary_report = generate_summary_report(run_log_path)
    
    print(f"\nReports generated:")
    print(f"- Exception Report: {exception_report}")
    print(f"- Summary Report: {summary_report}")