"""
数据质量验证工具
检测 OCR_for_Picking_New.csv 中的常见数据问题，特别是 Picked 数量错位问题
"""
import pandas as pd
import numpy as np
from pathlib import Path
from typing import List, Dict, Tuple, Any


class DataQualityValidator:
    """CSV数据质量验证器"""
    
    def __init__(self, csv_path: str):
        self.csv_path = Path(csv_path)
        self.issues = []
        self.warnings = []
        
    def validate_all(self) -> Dict[str, Any]:
        """
        运行所有验证检查
        
        Returns:
            dict: 验证结果包括 issues（严重问题）和 warnings（警告）
        """
        if not self.csv_path.exists():
            return {
                'status': 'error',
                'message': f'CSV file not found: {self.csv_path}',
                'issues': [],
                'warnings': []
            }
        
        df = pd.read_csv(self.csv_path)
        
        print("="*80)
        print(f"数据质量验证: {self.csv_path.name}")
        print("="*80)
        print(f"总行数: {len(df)}")
        print()
        
        # 运行所有检查
        self._check_required_columns(df)
        self._check_picked_alignment(df)
        self._check_quantity_reasonableness(df)
        self._check_missing_values(df)
        self._check_dif_calculation(df)
        self._check_operation_consistency(df)
        
        # 打印结果
        self._print_results()
        
        return {
            'status': 'completed',
            'total_rows': len(df),
            'issues': self.issues,
            'warnings': self.warnings
        }
    
    def _check_required_columns(self, df: pd.DataFrame):
        """检查必需列是否存在"""
        required = ['TO', 'Article', 'Ordered', 'Picked', 'UOM']
        missing = [col for col in required if col not in df.columns]
        
        if missing:
            self.issues.append({
                'type': 'MISSING_COLUMNS',
                'severity': 'HIGH',
                'message': f'缺少必需列: {missing}',
                'rows': []
            })
    
    def _check_picked_alignment(self, df: pd.DataFrame):
        """
        检查 Picked 数量错位问题
        问题模式：
        1. 连续行的 Picked 数量完全相同（可能复制了上一行）
        2. Picked/Ordered 比率异常（例如远大于合理范围）
        """
        if 'Picked' not in df.columns or 'Ordered' not in df.columns:
            return
        
        # 转换为数值
        df_num = df.copy()
        df_num['Picked'] = pd.to_numeric(df_num['Picked'], errors='coerce')
        df_num['Ordered'] = pd.to_numeric(df_num['Ordered'], errors='coerce')
        
        suspicious_rows = []
        
        # 检查1: 连续行 Picked 数量完全相同
        for i in range(1, len(df_num)):
            prev_picked = df_num.iloc[i-1]['Picked']
            curr_picked = df_num.iloc[i]['Picked']
            
            if pd.notna(prev_picked) and pd.notna(curr_picked):
                if prev_picked == curr_picked and prev_picked > 0:
                    # 检查是否是同一个物料（如果是同一物料，相同数量是正常的）
                    prev_article = str(df_num.iloc[i-1].get('Article', ''))
                    curr_article = str(df_num.iloc[i].get('Article', ''))
                    
                    if prev_article != curr_article:
                        suspicious_rows.append({
                            'row': i + 2,  # +2 because of 0-index and header
                            'issue': '连续行Picked数量相同但物料不同',
                            'prev_article': prev_article,
                            'curr_article': curr_article,
                            'picked': curr_picked
                        })
        
        if suspicious_rows:
            self.warnings.append({
                'type': 'DUPLICATE_PICKED_VALUES',
                'severity': 'MEDIUM',
                'message': f'发现 {len(suspicious_rows)} 行可能存在Picked数量复制错误',
                'details': suspicious_rows
            })
        
        # 检查2: Picked/Ordered 比率异常
        ratio_issues = []
        df_num['ratio'] = df_num['Picked'] / df_num['Ordered']
        
        # 比率 > 50 被认为异常（例如 Ordered=1, Picked=69.3）
        abnormal_mask = (df_num['ratio'] > 50) & (df_num['Ordered'] > 0)
        
        for idx in df_num[abnormal_mask].index:
            row_data = df_num.iloc[idx]
            ratio_issues.append({
                'row': idx + 2,  # +2 for Excel row number
                'article': str(row_data.get('Article', '')),
                'ordered': row_data['Ordered'],
                'picked': row_data['Picked'],
                'ratio': f"{row_data['ratio']:.1f}x",
                'issue': 'Picked数量远大于Ordered（可能抓取了错误的值）'
            })
        
        if ratio_issues:
            self.issues.append({
                'type': 'ABNORMAL_PICK_RATIO',
                'severity': 'HIGH',
                'message': f'发现 {len(ratio_issues)} 行的Picked/Ordered比率异常',
                'details': ratio_issues
            })
    
    def _check_quantity_reasonableness(self, df: pd.DataFrame):
        """检查数量的合理性"""
        if 'Picked' not in df.columns or 'Ordered' not in df.columns:
            return
        
        df_num = df.copy()
        df_num['Picked'] = pd.to_numeric(df_num['Picked'], errors='coerce')
        df_num['Ordered'] = pd.to_numeric(df_num['Ordered'], errors='coerce')
        
        # 检查负数
        negative_picked = df_num[df_num['Picked'] < 0]
        if len(negative_picked) > 0:
            self.issues.append({
                'type': 'NEGATIVE_QUANTITY',
                'severity': 'HIGH',
                'message': f'发现 {len(negative_picked)} 行Picked数量为负数',
                'rows': (negative_picked.index + 2).tolist()
            })
        
        negative_ordered = df_num[df_num['Ordered'] < 0]
        if len(negative_ordered) > 0:
            self.issues.append({
                'type': 'NEGATIVE_QUANTITY',
                'severity': 'HIGH',
                'message': f'发现 {len(negative_ordered)} 行Ordered数量为负数',
                'rows': (negative_ordered.index + 2).tolist()
            })
    
    def _check_missing_values(self, df: pd.DataFrame):
        """检查关键列的缺失值"""
        critical_columns = ['TO', 'Article', 'Ordered', 'Picked']
        
        for col in critical_columns:
            if col not in df.columns:
                continue
            
            missing_mask = df[col].isna() | (df[col].astype(str).str.strip() == '')
            missing_count = missing_mask.sum()
            
            if missing_count > 0:
                self.warnings.append({
                    'type': 'MISSING_VALUES',
                    'severity': 'MEDIUM',
                    'message': f'列 {col} 有 {missing_count} 行缺失值',
                    'rows': (df[missing_mask].index + 2).tolist()
                })
    
    def _check_dif_calculation(self, df: pd.DataFrame):
        """检查 Dif 列是否正确计算"""
        if 'Dif' not in df.columns:
            self.warnings.append({
                'type': 'MISSING_DIF_COLUMN',
                'severity': 'LOW',
                'message': 'Dif列不存在，需要运行预处理',
                'rows': []
            })
            return
        
        if 'Ordered' not in df.columns or 'Picked' not in df.columns:
            return
        
        df_num = df.copy()
        df_num['Ordered'] = pd.to_numeric(df_num['Ordered'], errors='coerce')
        df_num['Picked'] = pd.to_numeric(df_num['Picked'], errors='coerce')
        df_num['Dif'] = pd.to_numeric(df_num['Dif'], errors='coerce')
        
        # 计算预期的 Dif 值
        df_num['expected_dif'] = df_num['Ordered'] - df_num['Picked']
        
        # 检查是否有不一致
        tolerance = 0.01  # 允许小数点误差
        mismatch_mask = abs(df_num['Dif'] - df_num['expected_dif']) > tolerance
        mismatch_count = mismatch_mask.sum()
        
        if mismatch_count > 0:
            self.issues.append({
                'type': 'DIF_CALCULATION_ERROR',
                'severity': 'MEDIUM',
                'message': f'发现 {mismatch_count} 行Dif列计算不正确',
                'rows': (df_num[mismatch_mask].index + 2).tolist()
            })
        
        # 检查空值
        empty_dif = df_num['Dif'].isna()
        if empty_dif.sum() > 0:
            self.warnings.append({
                'type': 'EMPTY_DIF_VALUES',
                'severity': 'MEDIUM',
                'message': f'Dif列有 {empty_dif.sum()} 行为空，需要运行预处理',
                'rows': (df_num[empty_dif].index + 2).tolist()
            })
    
    def _check_operation_consistency(self, df: pd.DataFrame):
        """检查 Operation 列的一致性"""
        if 'Operation' not in df.columns:
            self.warnings.append({
                'type': 'MISSING_OPERATION_COLUMN',
                'severity': 'LOW',
                'message': 'Operation列不存在或为空，需要运行完整流程',
                'rows': []
            })
            return
        
        # 检查 Operation 值是否合法
        valid_operations = ['POST', 'DIFFERENCE', 'TO RECREATE', 'POSTWITHDIF']
        
        invalid_ops = df[
            ~df['Operation'].isin(valid_operations + ['', 'nan']) & 
            df['Operation'].notna()
        ]
        
        if len(invalid_ops) > 0:
            self.issues.append({
                'type': 'INVALID_OPERATION_VALUE',
                'severity': 'MEDIUM',
                'message': f'发现 {len(invalid_ops)} 行Operation值不合法',
                'details': [
                    {
                        'row': idx + 2,
                        'value': str(row['Operation'])
                    }
                    for idx, row in invalid_ops.iterrows()
                ]
            })
        
        # 检查空值
        empty_ops = df['Operation'].isna() | (df['Operation'].astype(str).str.strip() == '')
        if empty_ops.sum() > 0:
            self.warnings.append({
                'type': 'EMPTY_OPERATION_VALUES',
                'severity': 'LOW',
                'message': f'Operation列有 {empty_ops.sum()} 行为空，需要运行完整流程',
                'rows': []
            })
    
    def _print_results(self):
        """打印验证结果"""
        print("\n" + "="*80)
        print("验证结果总结")
        print("="*80)
        
        if not self.issues and not self.warnings:
            print("✅ 没有发现任何问题！数据质量良好。")
            return
        
        if self.issues:
            print(f"\n❌ 严重问题 ({len(self.issues)}个):")
            for i, issue in enumerate(self.issues, 1):
                print(f"\n{i}. [{issue['type']}] {issue['message']}")
                if 'details' in issue and isinstance(issue['details'], list):
                    for detail in issue['details'][:5]:  # 只显示前5个
                        if isinstance(detail, dict):
                            print(f"   - 行 {detail.get('row', '?')}: {detail.get('issue', str(detail))}")
                    if len(issue['details']) > 5:
                        print(f"   ... 还有 {len(issue['details']) - 5} 个问题")
                elif 'rows' in issue and issue['rows']:
                    rows_str = ', '.join(map(str, issue['rows'][:10]))
                    if len(issue['rows']) > 10:
                        rows_str += f" ... (共{len(issue['rows'])}行)"
                    print(f"   影响行: {rows_str}")
        
        if self.warnings:
            print(f"\n⚠️  警告 ({len(self.warnings)}个):")
            for i, warning in enumerate(self.warnings, 1):
                print(f"\n{i}. [{warning['type']}] {warning['message']}")
                if 'details' in warning and isinstance(warning['details'], list):
                    for detail in warning['details'][:3]:
                        if isinstance(detail, dict):
                            print(f"   - 行 {detail.get('row', '?')}: {detail.get('issue', str(detail))}")
                elif 'rows' in warning and warning['rows'] and len(warning['rows']) <= 10:
                    print(f"   影响行: {', '.join(map(str, warning['rows']))}")
        
        print("\n" + "="*80)


def validate_csv_quality(csv_path: str) -> Dict[str, Any]:
    """
    验证CSV数据质量的快捷函数
    
    Args:
        csv_path: CSV文件路径
        
    Returns:
        dict: 验证结果
    """
    validator = DataQualityValidator(csv_path)
    return validator.validate_all()


if __name__ == "__main__":
    # 测试验证器
    csv_path = Path(r"D:\File\AI\TAWA\data\inbox\OCR_for_Picking_New.csv")
    
    if csv_path.exists():
        result = validate_csv_quality(str(csv_path))
        
        print(f"\n最终状态: {result['status']}")
        print(f"严重问题: {len(result['issues'])}个")
        print(f"警告: {len(result['warnings'])}个")
    else:
        print(f"文件不存在: {csv_path}")


