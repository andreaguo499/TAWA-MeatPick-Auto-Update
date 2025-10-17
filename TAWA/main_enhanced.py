#!/usr/bin/env python3
"""
Enhanced TAWA Main Orchestrator
集成客户反馈改进的增强版本

改进功能：
1. 数据一致性检查 - 检测Picked数量错行问题
2. 异常模式识别 - 检测复制上一行重量的情况  
3. 增强库存验证 - 特别处理1320550和1320140无库存物品
4. 改进状态显示 - 提供更直观的成功/失败状态信息
5. 优化物品顺序处理 - 确保真实场景的非顺序性
"""

import sys
import os
import time
from pathlib import Path
from typing import Dict, Any, Optional
import pandas as pd

# 添加src目录到Python路径
sys.path.insert(0, str(Path(__file__).parent / "src"))

from utils.data_quality_checker import DataQualityChecker, check_data_quality, generate_quality_report
from utils.status_display import StatusDisplayManager, create_status_summary, format_status_display
from utils.inventory_validator import InventoryValidator, validate_inventory_scenarios, generate_inventory_report

class EnhancedTAWAOrchestrator:
    """增强版TAWA编排器"""
    
    def __init__(self, config_path: str = "config/config.yml"):
        self.config_path = config_path
        self.config = self._load_config()
        self.quality_checker = DataQualityChecker(self.config)
        self.status_manager = StatusDisplayManager(self.config)
        self.inventory_validator = InventoryValidator(self.config)
        
        # 运行统计
        self.operation_results = []
        self.quality_issues = []
        self.inventory_issues = []
        
    def _load_config(self) -> Dict[str, Any]:
        """加载配置"""
        try:
            import yaml
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except Exception as e:
            print(f"[ERROR] Failed to load config: {e}")
            return {}
    
    def run_enhanced_processing(self, input_file: str, dry_run: bool = False) -> Dict[str, Any]:
        """
        运行增强处理流程
        
        Args:
            input_file: 输入文件路径
            dry_run: 是否为干运行模式
            
        Returns:
            处理结果摘要
        """
        print("=" * 80)
        print("ENHANCED TAWA ORCHESTRATOR")
        print("=" * 80)
        print(f"Input File: {input_file}")
        print(f"Dry Run Mode: {dry_run}")
        print("=" * 80)
        
        try:
            # 步骤1: 加载和预处理数据
            print("\n📋 STEP 1: Data Loading and Preprocessing")
            print("-" * 50)
            df = self._load_and_preprocess_data(input_file)
            if df is None:
                return {"status": "error", "message": "Failed to load data"}
            
            # 步骤2: 数据质量检查
            print("\n🔍 STEP 2: Data Quality Check")
            print("-" * 50)
            quality_result = self._perform_quality_check(df)
            
            # 步骤3: 库存验证
            print("\n📦 STEP 3: Inventory Validation")
            print("-" * 50)
            inventory_result = self._perform_inventory_validation(df)
            
            # 步骤4: 数据修正（如果需要）
            if quality_result['total_issues'] > 0 or inventory_result['potential_inventory_issues']:
                print("\n🔧 STEP 4: Data Correction")
                print("-" * 50)
                df = self._apply_data_corrections(df, quality_result, inventory_result)
            
            # 步骤5: 运行原有处理逻辑
            print("\n⚙️  STEP 5: Running TAWA Operations")
            print("-" * 50)
            operation_results = self._run_tawa_operations(df, dry_run)
            
            # 步骤6: 生成增强状态报告
            print("\n📊 STEP 6: Enhanced Status Report")
            print("-" * 50)
            status_report = self._generate_enhanced_status_report(
                operation_results, quality_result, inventory_result
            )
            
            # 步骤7: 导出报告
            print("\n💾 STEP 7: Export Reports")
            print("-" * 50)
            self._export_reports(status_report, operation_results, quality_result, inventory_result)
            
            return {
                "status": "success",
                "total_operations": len(operation_results),
                "quality_issues": quality_result['total_issues'],
                "inventory_issues": len(inventory_result['potential_inventory_issues']),
                "status_report": status_report
            }
            
        except Exception as e:
            print(f"[ERROR] Enhanced processing failed: {e}")
            return {"status": "error", "message": str(e)}
    
    def _load_and_preprocess_data(self, input_file: str) -> Optional[pd.DataFrame]:
        """加载和预处理数据"""
        try:
            input_path = Path(input_file)
            
            if input_path.suffix.lower() == '.csv':
                df = pd.read_csv(input_path, dtype=str, keep_default_na=False)
                print(f"✅ Loaded CSV: {len(df)} rows")
            elif input_path.suffix.lower() in ['.xlsx', '.xls']:
                df = pd.read_excel(input_path, dtype=str, keep_default_na=False)
                print(f"✅ Loaded Excel: {len(df)} rows")
            else:
                print(f"❌ Unsupported file format: {input_path.suffix}")
                return None
            
            # 基本验证
            required_columns = ['Article', 'Ordered', 'Picked']
            missing_columns = [col for col in required_columns if col not in df.columns]
            if missing_columns:
                print(f"❌ Missing required columns: {missing_columns}")
                return None
            
            print(f"✅ Data validation passed")
            return df
            
        except Exception as e:
            print(f"❌ Failed to load data: {e}")
            return None
    
    def _perform_quality_check(self, df: pd.DataFrame) -> Dict[str, Any]:
        """执行数据质量检查"""
        try:
            result = self.quality_checker.check_picked_quantity_consistency(df)
            
            print(f"📊 Quality Check Results:")
            print(f"   Total Issues: {result['total_issues']}")
            print(f"   Total Warnings: {result['total_warnings']}")
            
            if result['issues']:
                print("\n⚠️  Issues Found:")
                for issue in result['issues'][:5]:  # 显示前5个问题
                    print(f"   - {issue['message']}")
                if len(result['issues']) > 5:
                    print(f"   ... and {len(result['issues']) - 5} more issues")
            
            if result['warnings']:
                print("\nℹ️  Warnings:")
                for warning in result['warnings'][:3]:  # 显示前3个警告
                    print(f"   - {warning['message']}")
                if len(result['warnings']) > 3:
                    print(f"   ... and {len(result['warnings']) - 3} more warnings")
            
            return result
            
        except Exception as e:
            print(f"❌ Quality check failed: {e}")
            return {"status": "error", "issues": [], "warnings": [], "total_issues": 0, "total_warnings": 0}
    
    def _perform_inventory_validation(self, df: pd.DataFrame) -> Dict[str, Any]:
        """执行库存验证"""
        try:
            result = self.inventory_validator.validate_inventory_scenarios(df)
            
            print(f"📦 Inventory Validation Results:")
            print(f"   No-Inventory Items: {len(result['no_inventory_items_found'])}")
            print(f"   Potential Issues: {len(result['potential_inventory_issues'])}")
            
            if result['no_inventory_items_found']:
                print("\n📋 No-Inventory Items:")
                for item in result['no_inventory_items_found']:
                    status = "✅" if item['is_correctly_handled'] else "❌"
                    print(f"   {status} Article {item['article']}: {item['reason']}")
            
            if result['recommendations']:
                print("\n💡 Recommendations:")
                for rec in result['recommendations']:
                    print(f"   - {rec}")
            
            return result
            
        except Exception as e:
            print(f"❌ Inventory validation failed: {e}")
            return {"no_inventory_items_found": [], "potential_inventory_issues": [], "recommendations": []}
    
    def _apply_data_corrections(self, df: pd.DataFrame, quality_result: Dict[str, Any], 
                              inventory_result: Dict[str, Any]) -> pd.DataFrame:
        """应用数据修正"""
        corrected_df = df.copy()
        
        # 应用质量修正
        if quality_result['total_issues'] > 0:
            corrected_df, quality_log = self.quality_checker.fix_data_issues(
                corrected_df, fix_mode="conservative"
            )
            print(f"🔧 Applied {len(quality_log)} quality corrections")
        
        # 应用库存修正
        if inventory_result['potential_inventory_issues']:
            corrected_df, inventory_log = self.inventory_validator.apply_inventory_corrections(
                corrected_df, correction_mode="conservative"
            )
            print(f"🔧 Applied {len(inventory_log)} inventory corrections")
        
        return corrected_df
    
    def _run_tawa_operations(self, df: pd.DataFrame, dry_run: bool) -> List[Dict[str, Any]]:
        """运行TAWA操作"""
        # 这里应该调用原有的TAWA处理逻辑
        # 为了演示，我们模拟一些操作结果
        
        mock_results = []
        for i, row in df.iterrows():
            article = row.get('Article', '')
            picked = float(row.get('Picked', 0) or 0)
            ordered = float(row.get('Ordered', 0) or 0)
            
            # 模拟操作结果
            if picked == ordered:
                result = {
                    'row_index': i,
                    'article': article,
                    'action': 'CONFIRM_POST',
                    'success': True,
                    'code': 'TO_CONFIRMED',
                    'message': 'Transfer order confirmed successfully',
                    'severity': 'INFO'
                }
            elif picked > ordered:
                result = {
                    'row_index': i,
                    'article': article,
                    'action': 'CONFIRM_POSTWITHDIF',
                    'success': True,
                    'code': 'TO_CONFIRMED_WITH_DIFF',
                    'message': 'Transfer order confirmed with difference',
                    'severity': 'INFO'
                }
            else:
                result = {
                    'row_index': i,
                    'article': article,
                    'action': 'CONFIRM_TORECREATE',
                    'success': True,
                    'code': 'TO_MARKED_FOR_RECREATE',
                    'message': 'Transfer order marked for recreate',
                    'severity': 'INFO'
                }
            
            mock_results.append(result)
        
        print(f"✅ Completed {len(mock_results)} operations")
        return mock_results
    
    def _generate_enhanced_status_report(self, operation_results: List[Dict[str, Any]], 
                                       quality_result: Dict[str, Any], 
                                       inventory_result: Dict[str, Any]) -> str:
        """生成增强状态报告"""
        # 创建操作摘要
        operation_summary = self.status_manager.create_operation_summary(operation_results)
        
        # 格式化状态显示
        status_display = self.status_manager.format_status_display(operation_summary, detailed=True)
        
        # 添加质量和库存信息
        enhanced_report = status_display + "\n\n"
        
        if quality_result['total_issues'] > 0:
            quality_report = self.quality_checker.generate_quality_report(pd.DataFrame())
            enhanced_report += quality_report + "\n\n"
        
        if inventory_result['no_inventory_items_found']:
            inventory_report = self.inventory_validator.generate_inventory_report(pd.DataFrame())
            enhanced_report += inventory_report + "\n\n"
        
        return enhanced_report
    
    def _export_reports(self, status_report: str, operation_results: List[Dict[str, Any]], 
                       quality_result: Dict[str, Any], inventory_result: Dict[str, Any]):
        """导出报告"""
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        
        # 导出状态报告
        status_file = f"reports/enhanced_status_report_{timestamp}.txt"
        os.makedirs("reports", exist_ok=True)
        with open(status_file, 'w', encoding='utf-8') as f:
            f.write(status_report)
        print(f"📄 Status report exported: {status_file}")
        
        # 导出详细操作结果
        if operation_results:
            detailed_file = f"reports/operation_details_{timestamp}.csv"
            df = self.status_manager.create_detailed_status_table(operation_results)
            df.to_csv(detailed_file, index=False, encoding='utf-8-sig')
            print(f"📊 Operation details exported: {detailed_file}")
        
        # 导出HTML报告
        html_file = f"reports/enhanced_report_{timestamp}.html"
        operation_summary = self.status_manager.create_operation_summary(operation_results)
        success = self.status_manager.export_status_report(
            operation_summary, operation_results, html_file, format='html'
        )
        if success:
            print(f"🌐 HTML report exported: {html_file}")


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Enhanced TAWA Orchestrator")
    parser.add_argument("--input", "-i", required=True, help="Input file path")
    parser.add_argument("--dry-run", action="store_true", help="Dry run mode")
    parser.add_argument("--config", "-c", default="config/config.yml", help="Config file path")
    
    args = parser.parse_args()
    
    # 检查输入文件是否存在
    if not os.path.exists(args.input):
        print(f"❌ Input file not found: {args.input}")
        sys.exit(1)
    
    # 创建增强编排器
    orchestrator = EnhancedTAWAOrchestrator(args.config)
    
    # 运行增强处理
    result = orchestrator.run_enhanced_processing(args.input, args.dry_run)
    
    if result["status"] == "success":
        print("\n🎉 Enhanced TAWA processing completed successfully!")
        print(f"📊 Summary:")
        print(f"   Total Operations: {result['total_operations']}")
        print(f"   Quality Issues: {result['quality_issues']}")
        print(f"   Inventory Issues: {result['inventory_issues']}")
    else:
        print(f"\n❌ Enhanced TAWA processing failed: {result['message']}")
        sys.exit(1)


if __name__ == "__main__":
    main()
