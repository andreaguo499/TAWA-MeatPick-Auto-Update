"""
Inventory Validator for TAWA
增强无库存物品处理逻辑，特别处理客户提到的1320550和1320140物品
"""

import pandas as pd
from typing import Dict, List, Any, Optional, Tuple
import logging

logger = logging.getLogger(__name__)

class InventoryValidator:
    """库存验证器"""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        # 客户明确提到的无库存物品
        self.known_no_inventory_items = {
            '1320550': {
                'reason': 'No inventory in Q system',
                'expected_behavior': 'Should be marked as TORECREATE even if picked',
                'handling_notes': 'Customer confirmed this item has no inventory but was picked'
            },
            '1320140': {
                'reason': 'No inventory in Q system', 
                'expected_behavior': 'Should be marked as TORECREATE even if picked',
                'handling_notes': 'Customer confirmed this item has no inventory but was picked'
            }
        }
        
    def validate_inventory_scenarios(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        验证库存场景，特别处理无库存物品
        
        Args:
            df: 输入数据框
            
        Returns:
            验证结果字典
        """
        validation_results = {
            'total_items': len(df),
            'no_inventory_items_found': [],
            'potential_inventory_issues': [],
            'recommendations': [],
            'validation_status': 'success'
        }
        
        # 检查已知的无库存物品
        for i, row in df.iterrows():
            article = str(row.get('Article', '')).strip()
            
            if article in self.known_no_inventory_items:
                item_info = self.known_no_inventory_items[article]
                picked_qty = float(row.get('Picked', 0) or 0)
                ordered_qty = float(row.get('Ordered', 0) or 0)
                operation = str(row.get('Operation', '')).strip()
                
                validation_results['no_inventory_items_found'].append({
                    'row_index': i,
                    'article': article,
                    'picked_qty': picked_qty,
                    'ordered_qty': ordered_qty,
                    'operation': operation,
                    'reason': item_info['reason'],
                    'expected_behavior': item_info['expected_behavior'],
                    'handling_notes': item_info['handling_notes'],
                    'is_correctly_handled': self._check_handling_correctness(operation, picked_qty, ordered_qty)
                })
        
        # 检查潜在的库存问题
        potential_issues = self._detect_potential_inventory_issues(df)
        validation_results['potential_inventory_issues'] = potential_issues
        
        # 生成建议
        recommendations = self._generate_inventory_recommendations(validation_results)
        validation_results['recommendations'] = recommendations
        
        return validation_results
    
    def _check_handling_correctness(self, operation: str, picked_qty: float, ordered_qty: float) -> bool:
        """
        检查无库存物品的处理是否正确
        
        Args:
            operation: 当前操作类型
            picked_qty: 捡取数量
            ordered_qty: 订单数量
            
        Returns:
            是否处理正确
        """
        # 对于无库存物品，即使被捡取了，也应该标记为TORECREATE
        # 因为系统中没有库存，无法确认
        if picked_qty > 0 and operation != 'TORECREATE':
            return False
        
        return True
    
    def _detect_potential_inventory_issues(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """
        检测潜在的库存问题
        
        Args:
            df: 输入数据框
            
        Returns:
            潜在问题列表
        """
        issues = []
        
        for i, row in df.iterrows():
            article = str(row.get('Article', '')).strip()
            picked_qty = float(row.get('Picked', 0) or 0)
            ordered_qty = float(row.get('Ordered', 0) or 0)
            operation = str(row.get('Operation', '')).strip()
            
            # 检查异常情况
            if picked_qty > ordered_qty * 10:  # 捡取数量超过订单数量10倍
                issues.append({
                    'type': 'excessive_picked_quantity',
                    'row_index': i,
                    'article': article,
                    'picked_qty': picked_qty,
                    'ordered_qty': ordered_qty,
                    'ratio': picked_qty / ordered_qty if ordered_qty > 0 else float('inf'),
                    'message': f'Picked quantity ({picked_qty}) is {picked_qty/ordered_qty:.1f}x larger than ordered ({ordered_qty})',
                    'suggestion': 'Verify if this is correct or if there is an inventory issue'
                })
            
            # 检查可能的库存溢出情况
            if picked_qty > 0 and operation == 'TORECREATE':
                issues.append({
                    'type': 'picked_but_torecreate',
                    'row_index': i,
                    'article': article,
                    'picked_qty': picked_qty,
                    'operation': operation,
                    'message': f'Item was picked ({picked_qty}) but marked as TORECREATE',
                    'suggestion': 'This might indicate inventory system inconsistency'
                })
        
        return issues
    
    def _generate_inventory_recommendations(self, validation_results: Dict[str, Any]) -> List[str]:
        """
        生成库存处理建议
        
        Args:
            validation_results: 验证结果
            
        Returns:
            建议列表
        """
        recommendations = []
        
        # 基于无库存物品的处理情况生成建议
        no_inventory_items = validation_results['no_inventory_items_found']
        if no_inventory_items:
            incorrectly_handled = [item for item in no_inventory_items if not item['is_correctly_handled']]
            
            if incorrectly_handled:
                recommendations.append(
                    f"Found {len(incorrectly_handled)} no-inventory items that may be incorrectly handled. "
                    "These items should be marked as TORECREATE even if they were picked, "
                    "since they have no inventory in the Q system."
                )
            else:
                recommendations.append(
                    f"All {len(no_inventory_items)} known no-inventory items are correctly handled."
                )
        
        # 基于潜在问题生成建议
        potential_issues = validation_results['potential_inventory_issues']
        if potential_issues:
            excessive_qty_issues = [issue for issue in potential_issues if issue['type'] == 'excessive_picked_quantity']
            if excessive_qty_issues:
                recommendations.append(
                    f"Found {len(excessive_qty_issues)} items with excessive picked quantities. "
                    "Please verify these quantities are correct."
                )
            
            picked_torecreate_issues = [issue for issue in potential_issues if issue['type'] == 'picked_but_torecreate']
            if picked_torecreate_issues:
                recommendations.append(
                    f"Found {len(picked_torecreate_issues)} items that were picked but marked as TORECREATE. "
                    "This might indicate inventory system inconsistency."
                )
        
        return recommendations
    
    def apply_inventory_corrections(self, df: pd.DataFrame, correction_mode: str = 'conservative') -> Tuple[pd.DataFrame, List[str]]:
        """
        应用库存修正
        
        Args:
            df: 输入数据框
            correction_mode: 修正模式 ('conservative', 'aggressive')
            
        Returns:
            Tuple[修正后的数据框, 修正日志]
        """
        corrected_df = df.copy()
        correction_log = []
        
        validation_results = self.validate_inventory_scenarios(corrected_df)
        
        if correction_mode == 'conservative':
            # 保守模式：只添加标记和建议
            corrected_df['Inventory_Issue'] = ""
            corrected_df['Inventory_Suggestion'] = ""
            
            for item in validation_results['no_inventory_items_found']:
                if not item['is_correctly_handled']:
                    row_idx = item['row_index']
                    corrected_df.loc[row_idx, 'Inventory_Issue'] = 'no_inventory_incorrectly_handled'
                    corrected_df.loc[row_idx, 'Inventory_Suggestion'] = 'Should be TORECREATE even if picked'
                    correction_log.append(f"Marked inventory issue in row {row_idx + 1}: {item['article']}")
        
        elif correction_mode == 'aggressive':
            # 激进模式：自动修正已知的无库存物品
            for item in validation_results['no_inventory_items_found']:
                if not item['is_correctly_handled']:
                    row_idx = item['row_index']
                    corrected_df.loc[row_idx, 'Operation'] = 'TORECREATE'
                    corrected_df.loc[row_idx, 'Inventory_Issue'] = 'auto_corrected_no_inventory'
                    corrected_df.loc[row_idx, 'Inventory_Suggestion'] = 'Auto-corrected to TORECREATE due to no inventory'
                    correction_log.append(f"Auto-corrected inventory handling in row {row_idx + 1}: {item['article']}")
        
        return corrected_df, correction_log
    
    def generate_inventory_report(self, df: pd.DataFrame) -> str:
        """
        生成库存验证报告
        
        Args:
            df: 输入数据框
            
        Returns:
            库存报告字符串
        """
        validation_results = self.validate_inventory_scenarios(df)
        
        report_lines = [
            "=" * 60,
            "TAWA INVENTORY VALIDATION REPORT",
            "=" * 60,
            f"Total Items: {validation_results['total_items']}",
            f"No-Inventory Items Found: {len(validation_results['no_inventory_items_found'])}",
            f"Potential Issues: {len(validation_results['potential_inventory_issues'])}",
            ""
        ]
        
        # 无库存物品详情
        if validation_results['no_inventory_items_found']:
            report_lines.append("📦 NO-INVENTORY ITEMS")
            report_lines.append("-" * 40)
            for item in validation_results['no_inventory_items_found']:
                status_icon = "✅" if item['is_correctly_handled'] else "❌"
                report_lines.append(f"{status_icon} Row {item['row_index'] + 1}: Article {item['article']}")
                report_lines.append(f"   Picked: {item['picked_qty']}, Ordered: {item['ordered_qty']}")
                report_lines.append(f"   Operation: {item['operation']}")
                report_lines.append(f"   Reason: {item['reason']}")
                if not item['is_correctly_handled']:
                    report_lines.append(f"   ⚠️  Expected: {item['expected_behavior']}")
                report_lines.append("")
        
        # 潜在问题
        if validation_results['potential_inventory_issues']:
            report_lines.append("⚠️  POTENTIAL INVENTORY ISSUES")
            report_lines.append("-" * 40)
            for issue in validation_results['potential_inventory_issues']:
                report_lines.append(f"Row {issue['row_index'] + 1}: {issue['message']}")
                report_lines.append(f"   Article: {issue['article']}")
                report_lines.append(f"   Suggestion: {issue['suggestion']}")
                report_lines.append("")
        
        # 建议
        if validation_results['recommendations']:
            report_lines.append("💡 RECOMMENDATIONS")
            report_lines.append("-" * 40)
            for i, rec in enumerate(validation_results['recommendations'], 1):
                report_lines.append(f"{i}. {rec}")
            report_lines.append("")
        
        report_lines.append("=" * 60)
        
        return "\n".join(report_lines)


def validate_inventory_scenarios(df: pd.DataFrame, config: Dict[str, Any] = None) -> Dict[str, Any]:
    """便捷函数：验证库存场景"""
    validator = InventoryValidator(config)
    return validator.validate_inventory_scenarios(df)


def generate_inventory_report(df: pd.DataFrame, config: Dict[str, Any] = None) -> str:
    """便捷函数：生成库存报告"""
    validator = InventoryValidator(config)
    return validator.generate_inventory_report(df)
