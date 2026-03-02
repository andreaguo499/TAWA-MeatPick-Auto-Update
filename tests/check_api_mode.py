#!/usr/bin/env python3
"""
简化的API模式检查脚本
不依赖requests库
"""

import os
import sys

def check_environment():
    """检查环境变量设置"""
    print("=" * 50)
    print("    TAWA API模式检查")
    print("=" * 50)
    print()
    
    # 检查API_MODE环境变量
    api_mode = os.getenv('API_MODE', 'not_set')
    print(f"当前 API_MODE 环境变量: {api_mode}")
    
    if api_mode == 'database':
        print("✅ 环境变量设置正确 - 使用真实数据库API")
    elif api_mode == 'mock':
        print("⚠️  环境变量设置为Mock模式")
        print("   请设置: $env:API_MODE='database'")
    elif api_mode == 'not_set':
        print("❌ 环境变量未设置")
        print("   请设置: $env:API_MODE='database'")
    else:
        print(f"❓ 未知的API_MODE值: {api_mode}")
        print("   有效值: 'database' 或 'mock'")
    
    print()
    
    # 检查Python路径
    print(f"Python路径: {sys.executable}")
    
    # 检查当前目录
    print(f"当前目录: {os.getcwd()}")
    
    # 检查项目文件
    required_files = [
        'run_api.py',
        'api/main.py',
        'config/database.py'
    ]
    
    print("\n检查项目文件:")
    all_files_exist = True
    for file in required_files:
        if os.path.exists(file):
            print(f"✅ {file}")
        else:
            print(f"❌ {file} - 文件不存在")
            all_files_exist = False
    
    print()
    
    if api_mode == 'database' and all_files_exist:
        print("🎉 配置正确！可以启动真实API模式")
        print("\n启动命令:")
        print("python run_api.py")
    else:
        print("❌ 配置需要修复")
        print("\n修复步骤:")
        print("1. 激活虚拟环境")
        print("2. 设置环境变量: $env:API_MODE='database'")
        print("3. 启动API: python run_api.py")

if __name__ == "__main__":
    check_environment()
