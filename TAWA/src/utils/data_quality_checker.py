"""
Data Quality Checker for TAWA
检测和处理数据质量问题，特别是客户反馈的Picked数量错行问题
"""

import pandas as pd
from typing import Dict, List, Tuple, Any
import logging

logger = logging.getLogger(__name__)

class DataQualityChecker:
    """数据质量检查器"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.issues_found = []
        
    def check_picked_quantity_consistency(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        检查Picked数量的一致性，检测客户反馈的"错行"问题
        
        问题模式：
        1. 连续行的Picked数量完全相同（可能是复制上一行）
        2. Picked数量与Ordered数量差异过大
        3. 异常的Picked数量模式
        """
        issues = []
        warnings = []
        
        # 确保必要的列存在
        required_cols = ['Article', 'Ordered', 'Picked', 'Operation']
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            return {
                'status': 'error',
                'message': f'Missing required columns: {missing_cols}',
                'issues': [],
                'warnings': []
            }
        
        # 转换数值列
        df_numeric = df.copy()
        df_numeric['Ordered'] = pd.to_numeric(df_numeric['Ordered'], errors='coerce')
        df_numeric['Picked'] = pd.to_numeric(df_numeric['Picked'], errors='coerce')
        
        # 检查1: 连续行Picked数量完全相同
        consecutive_identical = self._check_consecutive_identical_picked(df_numeric)
        if consecutive_identical:
            issues.extend(consecutive_identical)
        
        # 检查2: Picked数量与Ordered数量差异过大
        large_differences = self._check_large_quantity_differences(df_numeric)
        if large_differences:
            issues.extend(large_differences)
        
        # 检查3: 异常的Picked数量模式
        abnormal_patterns = self._check_abnormal_picked_patterns(df_numeric)
        if abnormal_patterns:
            issues.extend(abnormal_patterns)
        
        # 检查4: 无库存物品的特殊处理
        no_inventory_items = self._check_no_inventory_items(df_numeric)
        if no_inventory_items:
            warnings.extend(no_inventory_items)
        
        return {
            'status': 'success' if not issues else 'warning',
            'issues': issues,
            'warnings': warnings,
            'total_issues': len(issues),
            'total_warnings': len(warnings)
        }
    
    def _check_consecutive_identical_picked(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """检查连续行Picked数量完全相同的情况"""
        issues = []
        
        for i in range(1, len(df)):
            current_picked = df.iloc[i]['Picked']
            previous_picked = df.iloc[i-1]['Picked']
            
            # 跳过空值或无效值
            if pd.isna(current_picked) or pd.isna(previous_picked):
                continue
                
            # 检查是否完全相同
            if current_picked == previous_picked and current_picked != 0:
                current_article = df.iloc[i]['Article']
                previous_article = df.iloc[i-1]['Article']
                
                # 如果Article不同但Picked相同，标记为潜在问题
                if current_article != previous_article:
                    issues.append({
                        'type': 'consecutive_identical_picked',
                        'severity': 'warning',
                        'row_index': i,
                        'message': f'Row {i+1}: Picked quantity ({current_picked}) identical to previous row but different Article',
                        'details': {
                            'current_article': current_article,
                            'previous_article': previous_article,
                            'picked_quantity': current_picked,
                            'suggestion': 'Verify if this is correct or if it should be different'
                        }
                    })
        
        return issues
    
    def _check_large_quantity_differences(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """检查Picked与Ordered数量差异过大的情况"""
        issues = []
        
        for i, row in df.iterrows():
            ordered = row['Ordered']
            picked = row['Picked']
            
            if pd.isna(ordered) or pd.isna(picked):
                continue
            
            # 计算差异百分比
            if ordered > 0:
                diff_percent = abs(picked - ordered) / ordered * 100
                
                # 如果差异超过200%，标记为潜在问题
                if diff_percent > 200:
                    issues.append({
                        'type': 'large_quantity_difference',
                        'severity': 'warning',
                        'row_index': i,
                        'message': f'Row {i+1}: Large quantity difference - Ordered: {ordered}, Picked: {picked} ({diff_percent:.1f}% difference)',
                        'details': {
                            'article': row['Article'],
                            'ordered': ordered,
                            'picked': picked,
                            'difference_percent': diff_percent,
                            'suggestion': 'Verify if picked quantity is correct'
                        }
                    })
        
        return issues
    
    def _check_abnormal_picked_patterns(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """检查异常的Picked数量模式"""
        issues = []
        
        # 检查是否有大量相同的Picked值
        picked_counts = df['Picked'].value_counts()
        
        for picked_value, count in picked_counts.items():
            if pd.isna(picked_value) or picked_value == 0:
                continue
                
            # 如果有超过3行使用相同的Picked值，标记为潜在问题
            if count > 3:
                affected_rows = df[df['Picked'] == picked_value].index.tolist()
                issues.append({
                    'type': 'repeated_picked_value',
                    'severity': 'warning',
                    'row_indices': affected_rows,
                    'message': f'Picked value {picked_value} appears {count} times across multiple rows',
                    'details': {
                        'picked_value': picked_value,
                        'occurrence_count': count,
                        'affected_rows': [r+1 for r in affected_rows],
                        'suggestion': 'Verify if all occurrences are correct'
                    }
                })
        
        return issues
    
    def _check_no_inventory_items(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """检查无库存物品的处理情况"""
        warnings = []
        
        # 客户提到的特定物品
        no_inventory_items = ['1320550', '1320140']
        
        for i, row in df.iterrows():
            article = str(row['Article']).strip()
            if article in no_inventory_items:
                picked = row['Picked']
                ordered = row['Ordered']
                
                warnings.append({
                    'type': 'no_inventory_item',
                    'severity': 'info',
                    'row_index': i,
                    'message': f'Row {i+1}: Article {article} has no inventory in Q system',
                    'details': {
                        'article': article,
                        'ordered': ordered,
                        'picked': picked,
                        'note': 'This item was picked despite no inventory - verify handling'
                    }
                })
        
        return warnings
    
    def generate_quality_report(self, df: pd.DataFrame) -> str:
        """生成数据质量报告"""
        result = self.check_picked_quantity_consistency(df)
        
        report_lines = [
            "=" * 60,
            "TAWA Data Quality Report",
            "=" * 60,
            f"Total Issues Found: {result['total_issues']}",
            f"Total Warnings: {result['total_warnings']}",
            ""
        ]
        
        if result['issues']:
            report_lines.append("ISSUES FOUND:")
            report_lines.append("-" * 40)
            for issue in result['issues']:
                report_lines.append(f"⚠️  {issue['message']}")
                if 'details' in issue:
                    report_lines.append(f"   Article: {issue['details'].get('article', 'N/A')}")
                    report_lines.append(f"   Suggestion: {issue['details'].get('suggestion', 'N/A')}")
                report_lines.append("")
        
        if result['warnings']:
            report_lines.append("WARNINGS:")
            report_lines.append("-" * 40)
            for warning in result['warnings']:
                report_lines.append(f"ℹ️  {warning['message']}")
                if 'details' in warning:
                    report_lines.append(f"   Article: {warning['details'].get('article', 'N/A')}")
                    report_lines.append(f"   Note: {warning['details'].get('note', 'N/A')}")
                report_lines.append("")
        
        if not result['issues'] and not result['warnings']:
            report_lines.append("✅ No data quality issues found!")
        
        report_lines.append("=" * 60)
        
        return "\n".join(report_lines)
    
    def fix_data_issues(self, df: pd.DataFrame, fix_mode: str = "conservative") -> Tuple[pd.DataFrame, List[str]]:
        """
        修复发现的数据问题
        
        Args:
            df: 输入数据框
            fix_mode: 修复模式
                - "conservative": 保守模式，只标记问题不自动修复
                - "aggressive": 激进模式，尝试自动修复明显错误
        
        Returns:
            Tuple[修复后的数据框, 修复日志]
        """
        fixed_df = df.copy()
        fix_log = []
        
        if fix_mode == "conservative":
            # 保守模式：只添加问题标记列
            fixed_df['Data_Quality_Issue'] = ""
            fixed_df['Data_Quality_Suggestion'] = ""
            
            result = self.check_picked_quantity_consistency(fixed_df)
            
            for issue in result['issues']:
                row_idx = issue['row_index']
                fixed_df.loc[row_idx, 'Data_Quality_Issue'] = issue['type']
                fixed_df.loc[row_idx, 'Data_Quality_Suggestion'] = issue['details'].get('suggestion', '')
                fix_log.append(f"Marked issue in row {row_idx + 1}: {issue['type']}")
        
        elif fix_mode == "aggressive":
            # 激进模式：尝试自动修复
            result = self.check_picked_quantity_consistency(fixed_df)
            
            for issue in result['issues']:
                if issue['type'] == 'consecutive_identical_picked':
                    # 对于连续相同Picked值，设置为0并标记为需要手动检查
                    row_idx = issue['row_index']
                    fixed_df.loc[row_idx, 'Picked'] = 0
                    fixed_df.loc[row_idx, 'Data_Quality_Issue'] = 'auto_fixed_consecutive_identical'
                    fix_log.append(f"Auto-fixed consecutive identical picked in row {row_idx + 1}")
        
        return fixed_df, fix_log


def check_data_quality(df: pd.DataFrame, config: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    便捷函数：检查数据质量
    
    Args:
        df: 输入数据框
        config: 配置字典
        
    Returns:
        检查结果字典
    """
    checker = DataQualityChecker(config)
    return checker.check_picked_quantity_consistency(df)


def generate_quality_report(df: pd.DataFrame, config: Dict[str, Any] = None) -> str:
    """
    便捷函数：生成数据质量报告
    
    Args:
        df: 输入数据框
        config: 配置字典
        
    Returns:
        质量报告字符串
    """
    checker = DataQualityChecker(config)
    return checker.generate_quality_report(df)
