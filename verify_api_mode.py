#!/usr/bin/env python3
"""
TAWA API模式验证脚本
检查当前API是否使用真实数据库模式
"""

import requests
import sys
import json
from datetime import datetime

def check_api_mode():
    """检查API模式"""
    try:
        # 检查API根路径
        response = requests.get('http://localhost:8000/', timeout=5)
        if response.status_code == 200:
            data = response.json()
            mode = data.get('mode', 'unknown')
            message = data.get('message', '')
            
            print(f"✓ API服务运行正常")
            print(f"  消息: {message}")
            print(f"  模式: {mode}")
            
            if mode == 'database':
                print("🎉 成功！当前使用真实数据库API模式")
                return True
            elif mode == 'mock':
                print("⚠️  警告！当前使用Mock API模式")
                print("   请设置环境变量 API_MODE=database 并重启API服务")
                return False
            else:
                print(f"❓ 未知API模式: {mode}")
                return False
        else:
            print(f"❌ API服务响应异常: HTTP {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ 无法连接到API服务")
        print("   请确保API服务正在运行 (python run_api.py)")
        return False
    except requests.exceptions.Timeout:
        print("❌ API服务响应超时")
        return False
    except Exception as e:
        print(f"❌ 检查API模式时出错: {e}")
        return False

def check_api_endpoints():
    """检查API端点是否可用"""
    endpoints = [
        '/api/tasks/human-review',
        '/api/tasks',
    ]
    
    print("\n检查API端点...")
    all_ok = True
    
    for endpoint in endpoints:
        try:
            url = f'http://localhost:8000{endpoint}'
            response = requests.get(url, timeout=5)
            
            if response.status_code == 200:
                print(f"✓ {endpoint} - 正常")
            else:
                print(f"⚠️  {endpoint} - HTTP {response.status_code}")
                all_ok = False
                
        except Exception as e:
            print(f"❌ {endpoint} - 错误: {e}")
            all_ok = False
    
    return all_ok

def main():
    """主函数"""
    print("=" * 50)
    print("    TAWA API模式验证工具")
    print("=" * 50)
    print(f"检查时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # 检查API模式
    api_mode_ok = check_api_mode()
    
    if api_mode_ok:
        # 检查API端点
        endpoints_ok = check_api_endpoints()
        
        print("\n" + "=" * 50)
        if endpoints_ok:
            print("🎉 所有检查通过！API配置正确")
            print("   前端可以正常连接到真实数据库API")
        else:
            print("⚠️  API模式正确，但部分端点有问题")
            print("   请检查后端日志")
    else:
        print("\n" + "=" * 50)
        print("❌ API配置需要修复")
        print()
        print("修复步骤:")
        print("1. 停止当前API服务 (Ctrl+C)")
        print("2. 设置环境变量: set API_MODE=database")
        print("3. 重新启动API: python run_api.py")
        print("4. 运行此脚本验证: python verify_api_mode.py")
    
    print("\n按任意键退出...")
    input()

if __name__ == "__main__":
    main()
