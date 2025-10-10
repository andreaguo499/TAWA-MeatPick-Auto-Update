#!/usr/bin/env python3
"""
测试三个loop的集成工作流程
验证与VBA脚本的对应关系
"""

import pandas as pd
import sys
import os
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from orchestrators.loop1_confirm import run_loop1_confirm
from orchestrators.loop2_adjust_dn import run_loop2_adjust_dn
from orchestrators.loop3_create_confirm_to import run_loop3_create_confirm_to
from utils.io import load_yaml

def create_test_data():
    """创建测试数据，模拟VBA脚本的三种情况"""
    test_data = [
        # POST: ordered = picked
        {"TO": "2611950", "TO item": "10", "OB": "1234567890", "Ordered": 100, "Picked": 100, "UOM": "EA", "Ship To": "SITE1", "Item": "MAT001"},
        
        # POSTWITHDIF: ordered > picked  
        {"TO": "2611950", "TO item": "20", "OB": "1234567890", "Ordered": 50, "Picked": 40, "UOM": "EA", "Ship To": "SITE1", "Item": "MAT002"},
        
        # TORECREATE: ordered < picked
        {"TO": "2612000", "TO item": "10", "OB": "1234567891", "Ordered": 200, "Picked": 250, "UOM": "EA", "Ship To": "SITE2", "Item": "MAT003"},
        
        # 另一个TORECREATE情况，同一个OB
        {"TO": "2612000", "TO item": "20", "OB": "1234567891", "Ordered": 100, "Picked": 120, "UOM": "EA", "Ship To": "SITE2", "Item": "MAT004"},
        
        # 第三个TORECREATE情况，不同的OB
        {"TO": "2612001", "TO item": "10", "OB": "1234567892", "Ordered": 150, "Picked": 180, "UOM": "EA", "Ship To": "SITE3", "Item": "MAT005"},
    ]
    
    return pd.DataFrame(test_data)

def test_loop1():
    """测试Loop1: LT11确认"""
    print("=" * 60)
    print("测试 Loop1: LT11 确认")
    print("=" * 60)
    
    # 创建测试数据
    test_df = create_test_data()
    
    # 设置dry_run模式
    config = load_yaml("config/config.yml")
    config["guards"]["dry_run"] = True
    
    # 运行Loop1
    summary = run_loop1_confirm(test_df, config)
    
    print(f"Loop1 完成: {summary}")
    return summary

def test_loop2():
    """测试Loop2: LT21→VL02N 改DN数量"""
    print("=" * 60)
    print("测试 Loop2: LT21→VL02N 改DN数量")
    print("=" * 60)
    
    # 设置dry_run模式
    config = load_yaml("config/config.yml")
    config["guards"]["dry_run"] = True
    
    # 运行Loop2（会自动从run_log.csv读取to_recreate=true的行）
    summary = run_loop2_adjust_dn(None, config)
    
    print(f"Loop2 完成: {summary}")
    return summary

def test_loop3():
    """测试Loop3: LT03→LT23→LT11 批确认"""
    print("=" * 60)
    print("测试 Loop3: LT03→LT23→LT11 批确认")
    print("=" * 60)
    
    # 设置dry_run模式
    config = load_yaml("config/config.yml")
    config["guards"]["dry_run"] = True
    
    # 运行Loop3（会自动从run_log.csv读取to_recreate=true的行）
    summary = run_loop3_create_confirm_to(None, config)
    
    print(f"Loop3 完成: {summary}")
    return summary

def analyze_run_log():
    """分析run_log.csv，验证信号和状态"""
    print("=" * 60)
    print("分析 run_log.csv")
    print("=" * 60)
    
    log_path = "logs/run_log.csv"
    if not Path(log_path).exists():
        print(f"日志文件不存在: {log_path}")
        return
    
    df = pd.read_csv(log_path)
    
    print(f"总日志条目数: {len(df)}")
    print("\n按signal分组:")
    if 'signal' in df.columns:
        signal_counts = df['signal'].value_counts()
        print(signal_counts)
    
    print("\n按action分组:")
    if 'action' in df.columns:
        action_counts = df['action'].value_counts()
        print(action_counts)
    
    print("\n按signal2分组:")
    if 'signal2' in df.columns:
        signal2_counts = df['signal2'].value_counts()
        print(signal2_counts)
    
    print("\n按to_recreate分组:")
    if 'to_recreate' in df.columns:
        recreate_counts = df['to_recreate'].value_counts()
        print(recreate_counts)
    
    print("\n按code分组:")
    if 'code' in df.columns:
        code_counts = df['code'].value_counts()
        print(code_counts)
    
    print("\n详细日志:")
    print(df[['to', 'item', 'signal', 'action', 'to_recreate', 'signal2', 'code']].to_string())

def main():
    """主测试函数"""
    print("开始测试三个loop的集成工作流程")
    print("对应VBA脚本的流程:")
    print("1. Loop1: 规则判定 → LT11确认 (POST/POSTWITHDIF/TORECREATE)")
    print("2. Loop2: LT21→VL02N 改DN数量 (针对TORECREATE)")
    print("3. Loop3: LT03→LT23→LT11 批确认 (针对TORECREATE)")
    
    # 确保日志目录存在
    Path("logs").mkdir(exist_ok=True)
    
    # 清理之前的日志
    log_path = "logs/run_log.csv"
    if Path(log_path).exists():
        Path(log_path).unlink()
    
    try:
        # 测试Loop1
        loop1_summary = test_loop1()
        
        # 测试Loop2
        loop2_summary = test_loop2()
        
        # 测试Loop3
        loop3_summary = test_loop3()
        
        # 分析日志
        analyze_run_log()
        
        print("\n" + "=" * 60)
        print("集成测试完成")
        print("=" * 60)
        print(f"Loop1: {loop1_summary}")
        print(f"Loop2: {loop2_summary}")
        print(f"Loop3: {loop3_summary}")
        
    except Exception as e:
        print(f"测试过程中出现错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

