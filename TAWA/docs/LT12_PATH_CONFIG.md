# LT12 路径配置说明

## 📋 概述

`main.py` 中的 LT12 查询功能**完全基于配置**，没有硬编码路径。本文档说明如何配置输入路径。

## ✅ main.py 路径配置（已实现）

### 1. 配置文件方式

在 `config/config.yml` 中设置：

```yaml
excel:
  input_path: "data/inbox/OCR_for_Picking_New.csv"  # 相对路径
  # 或者
  input_path: "D:/File/AI/TAWA/data/inbox/OCR_for_Picking_New.csv"  # 绝对路径
```

运行：
```bash
python -m orchestrators.main
```

### 2. 命令行参数方式（推荐）

直接通过 `--input` 参数指定：

```bash
# 相对路径
python -m orchestrators.main --input data/inbox/OCR_for_Picking_New.csv

# 绝对路径
python -m orchestrators.main --input "D:\File\AI\TAWA\data\inbox\OCR_for_Picking_New.csv"

# 不同文件名
python -m orchestrators.main --input data/inbox/my_custom_file.csv
```

### 3. 动态路径示例

```bash
# 使用日期变量
python -m orchestrators.main --input "data/inbox/OCR_$(date +%Y%m%d).csv"

# 使用环境变量
export TAWA_INPUT="data/inbox/OCR_for_Picking_New.csv"
python -m orchestrators.main --input "$TAWA_INPUT"
```

## 🔍 路径解析流程

```
命令行 --input 参数
    ↓ (优先级最高)
config.yml 中的 excel.input_path
    ↓ (默认值)
LT12 查询使用此路径
```

### 代码实现

```python
# main.py 第 676 行
csv_input_path = config.get("excel", {}).get("input_path", "")

# 如果有 --input 参数，会在加载配置时覆盖
if args.input:
    effective_config["excel"]["input_path"] = args.input
```

## 📝 Jupyter Notebook 配置

如果需要在 notebook 中使用灵活路径，修改 Cell 10：

```python
# 从配置文件读取路径（推荐）
import yaml
with open('config/config.yml', 'r', encoding='utf-8') as f:
    config = yaml.safe_load(f)
CSV_PATH = Path(config.get('excel', {}).get('input_path', 
                'data/inbox/OCR_for_Picking_New.csv'))

# 或者使用环境变量
import os
CSV_PATH = Path(os.getenv('TAWA_INPUT', 
                'D:/File/AI/TAWA/data/inbox/OCR_for_Picking_New.csv'))
```

## 🎯 最佳实践

### 开发环境
```bash
# 使用相对路径（更灵活）
python -m orchestrators.main --input data/inbox/test.csv --env ECQ
```

### 生产环境
```bash
# 使用绝对路径（更明确）
python -m orchestrators.main \
  --input "D:/File/AI/TAWA/data/inbox/OCR_for_Picking_New.csv" \
  --env PRD
```

### 批处理脚本
```bash
#!/bin/bash
# process_daily.sh

DATE=$(date +%Y%m%d)
INPUT_FILE="data/inbox/OCR_${DATE}.csv"

if [ -f "$INPUT_FILE" ]; then
    python -m orchestrators.main --input "$INPUT_FILE"
else
    echo "Error: Input file not found: $INPUT_FILE"
    exit 1
fi
```

## 📂 支持的路径格式

### ✅ 支持

- ✅ 相对路径：`data/inbox/file.csv`
- ✅ 绝对路径：`D:/File/AI/TAWA/data/inbox/file.csv`
- ✅ Windows路径：`D:\File\AI\TAWA\data\inbox\file.csv`
- ✅ 正斜杠路径：`D:/File/AI/TAWA/data/inbox/file.csv`
- ✅ 环境变量：`$TAWA_INPUT` 或 `%TAWA_INPUT%`

### ❌ 不支持

- ❌ 通配符：`data/inbox/*.csv`
- ❌ 多个文件：`file1.csv,file2.csv`
- ❌ URL：`http://server/file.csv`

## 🔧 故障排除

### 问题：CSV 文件未找到

**检查路径**
```python
import os
from pathlib import Path

# 检查当前工作目录
print(f"CWD: {os.getcwd()}")

# 检查文件是否存在
csv_path = Path("data/inbox/OCR_for_Picking_New.csv")
print(f"File exists: {csv_path.exists()}")
print(f"Absolute path: {csv_path.absolute()}")
```

**解决方案**
1. 使用绝对路径
2. 确认当前工作目录正确
3. 检查文件名大小写（Linux 区分大小写）

### 问题：权限错误

**Windows**
```bash
# 以管理员身份运行
python -m orchestrators.main --input "C:\Protected\file.csv"
```

**Linux/Mac**
```bash
# 检查文件权限
chmod 644 data/inbox/OCR_for_Picking_New.csv
```

## 📊 配置验证脚本

创建 `verify_config.py`：

```python
#!/usr/bin/env python3
import sys
from pathlib import Path

# 检查配置
from orchestrators.main import load_and_merge_config

class MockArgs:
    def __init__(self, input_path=None):
        self.env = "ECQ"
        self.dry_run = False
        self.input = input_path
        self.run = "all"
        self.clear_state = False

# 测试默认配置
args = MockArgs()
config, colmap = load_and_merge_config(args)
csv_path = config.get("excel", {}).get("input_path", "")

print(f"📋 Configuration Check")
print(f"=" * 60)
print(f"Input path: {csv_path}")
print(f"File exists: {Path(csv_path).exists()}")
print(f"Absolute path: {Path(csv_path).absolute()}")

# 测试自定义路径
custom_path = "data/inbox/custom.csv"
args_custom = MockArgs(input_path=custom_path)
config_custom, _ = load_and_merge_config(args_custom)
custom_csv = config_custom.get("excel", {}).get("input_path", "")

print(f"\n📋 Custom Path Check")
print(f"=" * 60)
print(f"Input path: {custom_csv}")
print(f"Matches input: {custom_csv == custom_path}")
```

运行验证：
```bash
python verify_config.py
```

## 🎓 总结

✅ **main.py 完全动态化**
- 无硬编码路径
- 支持配置文件
- 支持命令行参数
- 优先级：命令行 > 配置文件 > 默认值

✅ **灵活配置方式**
1. `config/config.yml` - 团队共享配置
2. `--input` 参数 - 临时覆盖
3. 环境变量 - 自动化脚本

✅ **路径类型支持**
- 相对路径（推荐开发）
- 绝对路径（推荐生产）
- 跨平台兼容

---

**更新时间**: 2025-01-09  
**状态**: ✅ main.py 无硬编码，完全配置驱动







