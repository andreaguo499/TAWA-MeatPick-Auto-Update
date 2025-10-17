"""
Enhanced Status Display for TAWA
改进成功/失败状态显示，提供更直观的状态信息
"""

import pandas as pd
from typing import Dict, List, Any, Optional
from datetime import datetime
import json

class StatusDisplayManager:
    """状态显示管理器"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.status_summary = {}
        
    def create_operation_summary(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        创建操作摘要
        
        Args:
            results: 操作结果列表
            
        Returns:
            摘要字典
        """
        summary = {
            'total_operations': len(results),
            'successful': 0,
            'failed': 0,
            'skipped': 0,
            'warnings': 0,
            'success_rate': 0.0,
            'operation_breakdown': {},
            'error_details': [],
            'warning_details': []
        }
        
        for result in results:
            if result.get('success', False):
                summary['successful'] += 1
            elif result.get('code') == 'SKIPPED':
                summary['skipped'] += 1
            elif result.get('severity') == 'WARNING':
                summary['warnings'] += 1
                summary['warning_details'].append(result)
            else:
                summary['failed'] += 1
                summary['error_details'].append(result)
            
            # 统计操作类型
            operation_type = result.get('action', 'UNKNOWN')
            if operation_type not in summary['operation_breakdown']:
                summary['operation_breakdown'][operation_type] = {
                    'total': 0,
                    'successful': 0,
                    'failed': 0
                }
            
            summary['operation_breakdown'][operation_type]['total'] += 1
            if result.get('success', False):
                summary['operation_breakdown'][operation_type]['successful'] += 1
            else:
                summary['operation_breakdown'][operation_type]['failed'] += 1
        
        # 计算成功率
        if summary['total_operations'] > 0:
            summary['success_rate'] = (summary['successful'] / summary['total_operations']) * 100
        
        return summary
    
    def format_status_display(self, summary: Dict[str, Any], detailed: bool = False) -> str:
        """
        格式化状态显示
        
        Args:
            summary: 操作摘要
            detailed: 是否显示详细信息
            
        Returns:
            格式化的状态字符串
        """
        lines = [
            "=" * 80,
            "TAWA OPERATION STATUS REPORT",
            "=" * 80,
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "📊 OVERALL SUMMARY",
            "-" * 40,
            f"Total Operations: {summary['total_operations']}",
            f"✅ Successful: {summary['successful']}",
            f"❌ Failed: {summary['failed']}",
            f"⚠️  Warnings: {summary['warnings']}",
            f"⏭️  Skipped: {summary['skipped']}",
            f"📈 Success Rate: {summary['success_rate']:.1f}%",
            ""
        ]
        
        # 操作类型分解
        if summary['operation_breakdown']:
            lines.append("🔍 OPERATION BREAKDOWN")
            lines.append("-" * 40)
            for op_type, stats in summary['operation_breakdown'].items():
                success_rate = (stats['successful'] / stats['total'] * 100) if stats['total'] > 0 else 0
                lines.append(f"{op_type}:")
                lines.append(f"  Total: {stats['total']}, Success: {stats['successful']}, Failed: {stats['failed']}")
                lines.append(f"  Success Rate: {success_rate:.1f}%")
                lines.append("")
        
        # 详细信息
        if detailed:
            # 错误详情
            if summary['error_details']:
                lines.append("❌ ERROR DETAILS")
                lines.append("-" * 40)
                for i, error in enumerate(summary['error_details'][:10], 1):  # 只显示前10个错误
                    lines.append(f"{i}. {error.get('message', 'No message')}")
                    lines.append(f"   Code: {error.get('code', 'N/A')}")
                    lines.append(f"   Severity: {error.get('severity', 'N/A')}")
                    if 'to_number' in error and 'to_item' in error:
                        lines.append(f"   TO: {error['to_number']}-{error['to_item']}")
                    lines.append("")
                
                if len(summary['error_details']) > 10:
                    lines.append(f"... and {len(summary['error_details']) - 10} more errors")
                    lines.append("")
            
            # 警告详情
            if summary['warning_details']:
                lines.append("⚠️  WARNING DETAILS")
                lines.append("-" * 40)
                for i, warning in enumerate(summary['warning_details'][:5], 1):  # 只显示前5个警告
                    lines.append(f"{i}. {warning.get('message', 'No message')}")
                    lines.append(f"   Code: {warning.get('code', 'N/A')}")
                    if 'to_number' in warning and 'to_item' in warning:
                        lines.append(f"   TO: {warning['to_number']}-{warning['to_item']}")
                    lines.append("")
                
                if len(summary['warning_details']) > 5:
                    lines.append(f"... and {len(summary['warning_details']) - 5} more warnings")
                    lines.append("")
        
        lines.append("=" * 80)
        
        return "\n".join(lines)
    
    def create_detailed_status_table(self, results: List[Dict[str, Any]]) -> pd.DataFrame:
        """
        创建详细状态表格
        
        Args:
            results: 操作结果列表
            
        Returns:
            状态表格DataFrame
        """
        status_data = []
        
        for i, result in enumerate(results):
            status_data.append({
                'Row': i + 1,
                'TO': f"{result.get('to_number', '')}-{result.get('to_item', '')}",
                'Article': result.get('article', ''),
                'Action': result.get('action', ''),
                'Status': '✅ Success' if result.get('success', False) else '❌ Failed',
                'Code': result.get('code', ''),
                'Message': result.get('message', '')[:50] + '...' if len(result.get('message', '')) > 50 else result.get('message', ''),
                'Severity': result.get('severity', ''),
                'Retry_Count': result.get('retry_count', 0),
                'Duration_ms': result.get('duration_ms', 0)
            })
        
        return pd.DataFrame(status_data)
    
    def export_status_report(self, summary: Dict[str, Any], detailed_results: List[Dict[str, Any]], 
                           output_path: str, format: str = 'html') -> bool:
        """
        导出状态报告
        
        Args:
            summary: 操作摘要
            detailed_results: 详细结果
            output_path: 输出路径
            format: 格式 ('html', 'json', 'csv')
            
        Returns:
            是否成功导出
        """
        try:
            if format == 'html':
                return self._export_html_report(summary, detailed_results, output_path)
            elif format == 'json':
                return self._export_json_report(summary, detailed_results, output_path)
            elif format == 'csv':
                return self._export_csv_report(detailed_results, output_path)
            else:
                raise ValueError(f"Unsupported format: {format}")
        except Exception as e:
            print(f"[ERROR] Failed to export status report: {e}")
            return False
    
    def _export_html_report(self, summary: Dict[str, Any], detailed_results: List[Dict[str, Any]], 
                          output_path: str) -> bool:
        """导出HTML格式报告"""
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <title>TAWA Operation Status Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        .header {{ background-color: #f0f0f0; padding: 20px; border-radius: 5px; }}
        .summary {{ background-color: #e8f5e8; padding: 15px; margin: 10px 0; border-radius: 5px; }}
        .error {{ background-color: #ffe8e8; padding: 15px; margin: 10px 0; border-radius: 5px; }}
        .warning {{ background-color: #fff8e8; padding: 15px; margin: 10px 0; border-radius: 5px; }}
        table {{ border-collapse: collapse; width: 100%; margin: 10px 0; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #f2f2f2; }}
        .success {{ color: green; }}
        .failed {{ color: red; }}
        .warning {{ color: orange; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>TAWA Operation Status Report</h1>
        <p>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
    </div>
    
    <div class="summary">
        <h2>📊 Overall Summary</h2>
        <p><strong>Total Operations:</strong> {summary['total_operations']}</p>
        <p><strong>✅ Successful:</strong> {summary['successful']}</p>
        <p><strong>❌ Failed:</strong> {summary['failed']}</p>
        <p><strong>⚠️ Warnings:</strong> {summary['warnings']}</p>
        <p><strong>⏭️ Skipped:</strong> {summary['skipped']}</p>
        <p><strong>📈 Success Rate:</strong> {summary['success_rate']:.1f}%</p>
    </div>
"""
        
        # 添加错误详情
        if summary['error_details']:
            html_content += f"""
    <div class="error">
        <h2>❌ Error Details</h2>
        <table>
            <tr>
                <th>TO</th>
                <th>Article</th>
                <th>Action</th>
                <th>Code</th>
                <th>Message</th>
            </tr>
"""
            for error in summary['error_details']:
                html_content += f"""
            <tr>
                <td>{error.get('to_number', '')}-{error.get('to_item', '')}</td>
                <td>{error.get('article', '')}</td>
                <td>{error.get('action', '')}</td>
                <td>{error.get('code', '')}</td>
                <td>{error.get('message', '')}</td>
            </tr>
"""
            html_content += """
        </table>
    </div>
"""
        
        html_content += """
</body>
</html>
"""
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return True
    
    def _export_json_report(self, summary: Dict[str, Any], detailed_results: List[Dict[str, Any]], 
                          output_path: str) -> bool:
        """导出JSON格式报告"""
        report_data = {
            'timestamp': datetime.now().isoformat(),
            'summary': summary,
            'detailed_results': detailed_results
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False)
        
        return True
    
    def _export_csv_report(self, detailed_results: List[Dict[str, Any]], output_path: str) -> bool:
        """导出CSV格式报告"""
        df = self.create_detailed_status_table(detailed_results)
        df.to_csv(output_path, index=False, encoding='utf-8-sig')
        return True


def create_status_summary(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """便捷函数：创建状态摘要"""
    manager = StatusDisplayManager()
    return manager.create_operation_summary(results)


def format_status_display(summary: Dict[str, Any], detailed: bool = False) -> str:
    """便捷函数：格式化状态显示"""
    manager = StatusDisplayManager()
    return manager.format_status_display(summary, detailed)
