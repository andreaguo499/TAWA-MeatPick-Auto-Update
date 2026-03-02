"""
TAWA 部署环境检查脚本

用于检查部署到新电脑时所需的所有环境和依赖是否正确安装
运行方式: python check_deployment.py
"""

import sys
import os
import subprocess
import platform
from pathlib import Path

class Colors:
    """终端颜色"""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

def print_header(text):
    """打印标题"""
    print(f"\n{Colors.BLUE}{Colors.BOLD}{'='*60}{Colors.RESET}")
    print(f"{Colors.BLUE}{Colors.BOLD}{text:^60}{Colors.RESET}")
    print(f"{Colors.BLUE}{Colors.BOLD}{'='*60}{Colors.RESET}\n")

def print_success(text):
    """打印成功信息"""
    print(f"{Colors.GREEN}✓ {text}{Colors.RESET}")

def print_error(text):
    """打印错误信息"""
    print(f"{Colors.RED}✗ {text}{Colors.RESET}")

def print_warning(text):
    """打印警告信息"""
    print(f"{Colors.YELLOW}⚠ {text}{Colors.RESET}")

def print_info(text):
    """打印信息"""
    print(f"  {text}")

def check_python():
    """检查 Python 版本"""
    print_header("检查 Python 环境")
    
    version = sys.version_info
    version_str = f"{version.major}.{version.minor}.{version.micro}"
    
    print_info(f"Python 版本: {version_str}")
    
    if version.major == 3 and version.minor >= 8:
        print_success("Python 版本符合要求 (>= 3.8)")
        return True
    else:
        print_error(f"Python 版本过低，需要 3.8+，当前版本: {version_str}")
        return False

def check_command(command, name, version_arg="--version", required_version=None):
    """检查命令是否可用"""
    try:
        result = subprocess.run(
            [command, version_arg],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            version_output = result.stdout.strip() or result.stderr.strip()
            version_line = version_output.split('\n')[0]
            print_info(f"{name}: {version_line}")
            print_success(f"{name} 已安装")
            return True
    except FileNotFoundError:
        print_error(f"{name} 未找到，请先安装 {name}")
        return False
    except subprocess.TimeoutExpired:
        print_error(f"{name} 命令超时")
        return False
    except Exception as e:
        print_error(f"检查 {name} 时出错: {str(e)}")
        return False

def check_nodejs():
    """检查 Node.js"""
    print_header("检查 Node.js 环境")
    
    node_ok = check_command("node", "Node.js", "--version")
    npm_ok = check_command("npm", "npm", "--version")
    
    return node_ok and npm_ok

def check_mongodb():
    """检查 MongoDB"""
    print_header("检查 MongoDB")
    
    # 检查 mongosh
    if check_command("mongosh", "MongoDB Shell", "--version"):
        return True
    
    # 检查 mongo
    if check_command("mongo", "MongoDB (legacy)", "--version"):
        print_warning("检测到旧版 MongoDB 命令行工具，建议使用 mongosh")
        return True
    
    print_error("MongoDB 未安装或未添加到 PATH")
    print_info("如果使用 MongoDB Atlas（云端），可以忽略此错误")
    return False

def check_tesseract():
    """检查 Tesseract OCR"""
    print_header("检查 Tesseract OCR")
    
    if check_command("tesseract", "Tesseract OCR", "--version"):
        return True
    
    print_error("Tesseract OCR 未安装或未添加到 PATH")
    print_info("下载地址: https://github.com/UB-Mannheim/tesseract/wiki")
    return False

def check_project_structure():
    """检查项目文件结构"""
    print_header("检查项目文件结构")
    
    project_root = Path(__file__).parent
    print_info(f"项目根目录: {project_root}")
    
    required_files = [
        "form_recognizer.py",
        "run_api.py",
        "requirements.txt",
        "api/main.py",
        "config/database.py",
        "models/type.py",
        "frontend/package.json",
    ]
    
    required_dirs = [
        "api",
        "config",
        "models",
        "frontend",
        "input_pdfs",
        "gemini_output",
    ]
    
    all_ok = True
    
    # 检查文件
    for file_path in required_files:
        full_path = project_root / file_path
        if full_path.exists():
            print_success(f"文件存在: {file_path}")
        else:
            print_error(f"文件缺失: {file_path}")
            all_ok = False
    
    # 检查目录
    for dir_path in required_dirs:
        full_path = project_root / dir_path
        if full_path.exists() and full_path.is_dir():
            print_success(f"目录存在: {dir_path}")
        else:
            print_error(f"目录缺失: {dir_path}")
            all_ok = False
    
    return all_ok

def check_env_file():
    """检查 .env 配置文件"""
    print_header("检查配置文件")
    
    project_root = Path(__file__).parent
    env_file = project_root / ".env"
    
    if not env_file.exists():
        print_error(".env 文件不存在")
        print_info("请在项目根目录创建 .env 文件")
        print_info("参考 env_template.txt 或部署指南")
        return False
    
    print_success(".env 文件存在")
    
    # 检查必需的环境变量
    required_vars = [
        "GOOGLE_API_KEY",
        "MONGO_URL",
        "DATABASE_NAME",
        "API_MODE",
    ]
    
    env_content = env_file.read_text(encoding='utf-8')
    missing_vars = []
    
    for var in required_vars:
        if var not in env_content or f"{var}=" not in env_content:
            missing_vars.append(var)
            print_warning(f"配置项缺失或未设置: {var}")
        else:
            # 检查是否有值
            for line in env_content.split('\n'):
                if line.strip().startswith(f"{var}="):
                    value = line.split('=', 1)[1].strip()
                    if value and not value.startswith('#'):
                        print_success(f"配置项已设置: {var}")
                    else:
                        print_warning(f"配置项未赋值: {var}")
                        missing_vars.append(var)
                    break
    
    if missing_vars:
        print_warning(f"请设置以下配置项: {', '.join(missing_vars)}")
        return False
    
    return True

def check_python_dependencies():
    """检查 Python 依赖"""
    print_header("检查 Python 依赖包")
    
    project_root = Path(__file__).parent
    requirements_file = project_root / "requirements.txt"
    
    if not requirements_file.exists():
        print_error("requirements.txt 文件不存在")
        return False
    
    print_info("读取 requirements.txt...")
    
    critical_packages = [
        "fastapi",
        "uvicorn",
        "pymongo",
        "google-generativeai",
        "pytesseract",
        "pdf2image",
        "pillow",
        "opencv-python",
        "pandas",
    ]
    
    all_ok = True
    
    for package in critical_packages:
        try:
            __import__(package.replace('-', '_'))
            print_success(f"{package} 已安装")
        except ImportError:
            print_error(f"{package} 未安装")
            all_ok = False
    
    if not all_ok:
        print_info("运行以下命令安装缺失的依赖:")
        print_info("  pip install -r requirements.txt")
    
    return all_ok

def check_frontend_dependencies():
    """检查前端依赖"""
    print_header("检查前端依赖")
    
    project_root = Path(__file__).parent
    frontend_dir = project_root / "frontend"
    node_modules = frontend_dir / "node_modules"
    package_json = frontend_dir / "package.json"
    
    if not package_json.exists():
        print_error("frontend/package.json 不存在")
        return False
    
    print_success("package.json 存在")
    
    if not node_modules.exists() or not node_modules.is_dir():
        print_error("node_modules 目录不存在")
        print_info("运行以下命令安装前端依赖:")
        print_info("  cd frontend")
        print_info("  npm install")
        return False
    
    print_success("node_modules 目录存在")
    
    # 检查关键依赖
    critical_deps = ["react", "antd", "axios", "react-pdf"]
    for dep in critical_deps:
        dep_path = node_modules / dep
        if dep_path.exists():
            print_success(f"{dep} 已安装")
        else:
            print_warning(f"{dep} 可能未安装")
    
    return True

def check_ports():
    """检查端口占用"""
    print_header("检查端口占用")
    
    import socket
    
    ports = {
        8000: "后端 API",
        3000: "前端开发服务器",
    }
    
    all_ok = True
    
    for port, service in ports.items():
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        result = sock.connect_ex(('localhost', port))
        sock.close()
        
        if result == 0:
            print_warning(f"端口 {port} 已被占用 ({service})")
            print_info("可能已有服务在运行，或需要终止占用端口的进程")
        else:
            print_success(f"端口 {port} 可用 ({service})")
    
    return all_ok

def print_summary(results):
    """打印检查结果摘要"""
    print_header("检查结果摘要")
    
    total = len(results)
    passed = sum(1 for r in results.values() if r)
    failed = total - passed
    
    print_info(f"总检查项: {total}")
    print_info(f"通过: {passed}")
    print_info(f"失败: {failed}")
    
    if failed == 0:
        print_success("\n所有检查项通过！系统已准备就绪。")
        print_info("\n接下来可以:")
        print_info("  1. 启动后端: python run_api.py")
        print_info("  2. 启动前端: cd frontend && npm start")
        print_info("  3. 启动识别: python form_recognizer.py")
    else:
        print_warning(f"\n有 {failed} 项检查未通过，请根据上述提示解决问题。")
        print_info("\n详细部署指南请查看:")
        print_info("  - DEPLOYMENT_GUIDE.md (详细版)")
        print_info("  - 快速部署步骤.md (快速版)")

def main():
    """主函数"""
    print(f"\n{Colors.BOLD}TAWA 部署环境检查工具{Colors.RESET}")
    print(f"系统: {platform.system()} {platform.release()}")
    print(f"Python: {sys.version}")
    
    results = {}
    
    # 执行所有检查
    results["Python"] = check_python()
    results["Node.js"] = check_nodejs()
    results["MongoDB"] = check_mongodb()
    results["Tesseract"] = check_tesseract()
    results["项目结构"] = check_project_structure()
    results["配置文件"] = check_env_file()
    results["Python依赖"] = check_python_dependencies()
    results["前端依赖"] = check_frontend_dependencies()
    results["端口检查"] = check_ports()
    
    # 打印摘要
    print_summary(results)
    
    # 返回退出码
    if all(results.values()):
        return 0
    else:
        return 1

if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print(f"\n\n{Colors.YELLOW}检查已取消{Colors.RESET}")
        sys.exit(1)
    except Exception as e:
        print(f"\n{Colors.RED}发生错误: {str(e)}{Colors.RESET}")
        import traceback
        traceback.print_exc()
        sys.exit(1)



