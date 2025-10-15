# LT12 快速开始指南

## 🚀 一分钟上手

### ✅ 验证结果

```
✅ main.py 无硬编码路径
✅ 支持配置文件路径
✅ 支持命令行参数覆盖
✅ 支持绝对路径和相对路径
✅ 函数通过参数接收路径
```

## 📋 三种使用方式

### 方式 1️⃣ : 使用默认配置（最简单）

编辑 `config/config.yml`:
```yaml
excel:
  input_path: "data/inbox/OCR_for_Picking_New.csv"
```

运行：
```bash
python -m orchestrators.main
```

### 方式 2️⃣ : 命令行参数（推荐）

```bash
# 相对路径
python -m orchestrators.main --input data/inbox/OCR_for_Picking_New.csv

# 绝对路径
python -m orchestrators.main --input "D:\File\AI\TAWA\data\inbox\OCR_for_Picking_New.csv"

# 自定义文件
python -m orchestrators.main --input data/inbox/my_custom_file.csv
```

### 方式 3️⃣ : 环境变量（自动化）

**Windows PowerShell:**
```powershell
$env:TAWA_INPUT="data\inbox\OCR_for_Picking_New.csv"
python -m orchestrators.main --input $env:TAWA_INPUT
```

**Linux/Mac:**
```bash
export TAWA_INPUT="data/inbox/OCR_for_Picking_New.csv"
python -m orchestrators.main --input "$TAWA_INPUT"
```

## 🔧 常用命令

### 开发环境测试
```bash
# 干运行模式（不实际操作 SAP）
python -m orchestrators.main --input data/inbox/test.csv --dry-run --env ECQ
```

### 只运行 LT12 + Loop1
```bash
python -m orchestrators.main --input data/inbox/OCR_for_Picking_New.csv --run loop1
```

### 生产环境运行
```bash
python -m orchestrators.main \
  --input "D:\File\AI\TAWA\data\inbox\OCR_for_Picking_New.csv" \
  --env PRD \
  --run all
```

## 📂 路径格式

### ✅ 支持的格式

| 格式 | 示例 | 说明 |
|-----|------|------|
| 相对路径 | `data/inbox/file.csv` | 相对于项目根目录 |
| 绝对路径 (正斜杠) | `D:/File/AI/TAWA/data/inbox/file.csv` | Windows 推荐 |
| 绝对路径 (反斜杠) | `D:\File\AI\TAWA\data\inbox\file.csv` | 需要加引号 |
| 环境变量 | `$TAWA_INPUT` 或 `%TAWA_INPUT%` | 适合脚本 |

### ❌ 不支持的格式

- ❌ 通配符: `data/inbox/*.csv`
- ❌ 多个文件: `file1.csv,file2.csv`
- ❌ 网络路径: `\\server\share\file.csv` (需转换为绝对路径)

## 🎯 执行流程

```
1. 读取 config.yml 配置
2. 应用 --input 参数（如果提供）
3. 加载 Excel/CSV 数据
4. [PRE-LOOP1] LT12 查询填充 TO item    ← 这里使用配置的路径
5. Loop1: TO 确认
6. Loop2: DN 调整
7. Loop3: TO 创建和确认
```

## 💡 实际案例

### 案例 1: 日常处理
```bash
# 每天处理固定文件
python -m orchestrators.main --input data/inbox/OCR_for_Picking_New.csv
```

### 案例 2: 批量处理脚本
```bash
#!/bin/bash
# process_all.sh

for file in data/inbox/*.csv; do
    echo "Processing $file..."
    python -m orchestrators.main --input "$file"
done
```

### 案例 3: 定时任务
```bash
# Windows Task Scheduler
"D:\Python\python.exe" -m orchestrators.main \
  --input "D:\File\AI\TAWA\data\inbox\OCR_for_Picking_New.csv" \
  --env PRD
```

## 🔍 验证配置

检查当前配置：
```python
from orchestrators.main import load_and_merge_config

class MockArgs:
    def __init__(self):
        self.env = "ECQ"
        self.dry_run = False
        self.input = None
        self.run = "all"
        self.clear_state = False
        self.validate = False
        self.ls26_snapshot = False

config, _ = load_and_merge_config(MockArgs())
print(f"当前路径: {config['excel']['input_path']}")
```

## 📞 故障排查

### 问题: 文件未找到

**检查步骤:**
1. 验证文件路径正确
2. 确认文件存在
3. 检查文件权限
4. 使用绝对路径测试

```bash
# 检查文件是否存在
python -c "from pathlib import Path; print(Path('data/inbox/OCR_for_Picking_New.csv').exists())"
```

### 问题: 路径包含空格

**解决方案:** 使用引号
```bash
# Windows
python -m orchestrators.main --input "data/inbox/OCR for Picking New.csv"

# Linux/Mac
python -m orchestrators.main --input 'data/inbox/OCR for Picking New.csv'
```

## 📚 更多信息

- 详细配置: [LT12_PATH_CONFIG.md](LT12_PATH_CONFIG.md)
- 技术文档: [LT12_INTEGRATION.md](LT12_INTEGRATION.md)
- 项目主配置: `config/config.yml`

---

**要点总结:**
- ✅ **无硬编码** - 所有路径通过配置或参数指定
- ✅ **灵活配置** - 支持配置文件、命令行、环境变量
- ✅ **跨平台** - Windows/Linux/Mac 通用
- ✅ **易于维护** - 一处配置，多处使用

**更新时间**: 2025-01-09







