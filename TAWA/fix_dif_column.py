#!/usr/bin/env python3
"""
Dif列修复脚本 - 解决Dif列一直没有生成的问题

问题分析：
1. 配置映射错误：diff_col映射到"K"，但实际列名是"Dif"
2. 缺失写回逻辑：虽然计算了diff值，但从未写回CSV
3. 数据流断裂：diff值只在内部使用，没有回写到源数据

解决方案：
1. 修复配置映射
2. 添加Dif列写回逻辑
3. 提供手动计算Dif列的选项
"""

import pandas as pd
import numpy as np
from pathlib import Path
import yaml
import re
from typing import Dict, Any, Optional

def fix_column_mapping():
    """修复列映射配置"""
    config_path = Path("config/column_map.yml")
    
    if not config_path.exists():
        print(f"✗ 配置文件不存在: {config_path}")
        return False
    
    # 读取当前配置
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    # 修复diff_col映射
    if config.get('columns', {}).get('diff_col') == 'K':
        config['columns']['diff_col'] = 'Dif'
        print("✓ 修复diff_col映射: K -> Dif")
        
        # 保存修复后的配置
        with open(config_path, 'w', encoding='utf-8') as f:
            yaml.dump(config, f, default_flow_style=False, allow_unicode=True)
        
        print(f"✓ 配置文件已更新: {config_path}")
        return True
    else:
        print("✓ diff_col映射已经是正确的")
        return True

def calculate_dif_column(csv_path: str, method: str = "simple") -> pd.DataFrame:
    """
    计算Dif列的值
    
    Args:
        csv_path: CSV文件路径
        method: 计算方法
            - "simple": 简单计算 Picked - Ordered
            - "advanced": 基于Operation类型计算
    """
    
    # 加载CSV
    df = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
    print(f"✓ 加载CSV: {len(df)} 行")
    
    # 确保Dif列存在
    if "Dif" not in df.columns:
        df["Dif"] = ""
        print("✓ 添加Dif列")
    
    dif_updates = 0
    
    for idx, row in df.iterrows():
        try:
            picked = float(str(row.get("Picked", 0)).replace(",", "").strip() or 0)
            ordered = float(str(row.get("Ordered", 0)).replace(",", "").strip() or 0)
            operation = str(row.get("Operation", "")).strip().upper()
            
            if method == "simple":
                # 简单计算：Picked - Ordered
                dif_value = picked - ordered
                
            elif method == "advanced":
                # 基于Operation类型的高级计算
                if operation == "POST":
                    dif_value = 0.0  # 无差异
                elif operation == "POSTWITHDIF":
                    dif_value = picked - ordered  # 正差异
                elif operation == "TORECREATE":
                    dif_value = picked - ordered  # 负差异
                else:
                    dif_value = picked - ordered  # 默认计算
            else:
                dif_value = picked - ordered
            
            # 只更新有意义的差异
            if abs(dif_value) > 0.001:  # 避免浮点精度问题
                df.at[idx, "Dif"] = f"{dif_value:.3f}"
                dif_updates += 1
                print(f"  行 {idx+1}: Picked={picked}, Ordered={ordered}, Operation={operation}, Dif={dif_value:.3f}")
            else:
                df.at[idx, "Dif"] = "0.000"
                
        except Exception as e:
            print(f"  行 {idx+1}: 计算Dif时出错 - {e}")
            df.at[idx, "Dif"] = ""
    
    # 保存更新后的CSV
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    print(f"✓ 更新CSV文件: {csv_path}")
    print(f"✓ Dif列更新数量: {dif_updates}")
    
    return df

def enhance_loop2_with_dif_support():
    """为Loop2添加Dif列支持"""
    
    loop2_path = Path("src/orchestrators/loop2_adjust_dn.py")
    
    if not loop2_path.exists():
        print(f"✗ Loop2文件不存在: {loop2_path}")
        return False
    
    # 读取当前Loop2代码
    with open(loop2_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 检查是否已经有Dif列支持
    if "update_dif_column" in content:
        print("✓ Loop2已经有Dif列支持")
        return True
    
    # 添加Dif列支持代码
    dif_support_code = '''
def update_dif_column(df: pd.DataFrame, ob: str, item: str, diff_value: float):
    """更新Dif列的值"""
    mask = (df["OB"].astype(str).str.strip() == str(ob).strip()) & \\
           (df["Item"].astype(str).str.strip() == str(item).strip())
    
    if mask.any():
        df.loc[mask, "Dif"] = f"{diff_value:.3f}"
        print(f"  ✓ 更新Dif列: OB={ob}, Item={item}, Dif={diff_value:.3f}")
        return True
    return False
'''
    
    # 在适当位置插入代码
    if "def out_row" in content:
        # 在out_row函数前插入
        content = content.replace("def out_row", dif_support_code + "\ndef out_row")
        print("✓ 在Loop2中添加Dif列支持函数")
    else:
        print("⚠ 无法找到合适的位置插入Dif列支持代码")
        return False
    
    # 保存修改后的代码
    with open(loop2_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"✓ Loop2文件已更新: {loop2_path}")
    return True

def main():
    """主函数"""
    print("=" * 60)
    print("Dif列修复脚本")
    print("=" * 60)
    
    # 1. 修复配置映射
    print("\n1. 修复配置映射...")
    fix_column_mapping()
    
    # 2. 计算Dif列
    print("\n2. 计算Dif列...")
    csv_path = r"D:\File\AI\TAWA\data\inbox\Generate\OCR_for_Picking_New.csv"
    
    if Path(csv_path).exists():
        df = calculate_dif_column(csv_path, method="advanced")
        
        # 显示结果摘要
        non_empty_dif = df[df["Dif"].str.strip() != ""]
        print(f"\n摘要:")
        print(f"  总行数: {len(df)}")
        print(f"  有Dif值的行数: {len(non_empty_dif)}")
        
        if len(non_empty_dif) > 0:
            print(f"\n前5行Dif值:")
            print(non_empty_dif[["TO", "TO item", "Picked", "Ordered", "Operation", "Dif"]].head())
    else:
        print(f"✗ CSV文件不存在: {csv_path}")
    
    # 3. 增强Loop2支持
    print("\n3. 增强Loop2支持...")
    enhance_loop2_with_dif_support()
    
    print("\n" + "=" * 60)
    print("Dif列修复完成!")
    print("=" * 60)

if __name__ == "__main__":
    main()
