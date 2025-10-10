# 路径映射指南

## 概述
本文档说明了TAWA项目中路径配置的迁移和映射关系，确保所有文件都保存在项目内部，不依赖外部目录结构。

## 路径迁移对照表

### 旧路径 → 新路径映射

| 功能 | 旧路径 | 新路径 | 说明 |
|------|--------|--------|------|
| Excel报告输出 | `D:\File\AI\TAWA\data\inbox\Input` | `reports/excel_output/` | 审核提交的Excel文件 |
| Line#映射报告 | `D:\File\AI\TAWA-main\reports\YYYYMMDD` | `reports/YYYYMMDD/` | Line#映射报告 |
| PDF输入文件 | `D:\File\AI\TAWA-main\input_pdfs\processed\` | `input_pdfs/processed/` | 已处理的PDF文件 |
| JSON结果文件 | `D:\File\AI\TAWA-main\gemini_output\` | `gemini_output/` | Gemini处理结果 |

## 新的目录结构

```
TAWA-main/
├── input_pdfs/
│   ├── processed/           # 已处理的PDF文件
│   └── (待处理PDF文件)
├── gemini_output/
│   ├── 2820_001/           # 按PDF名称组织的输出
│   │   ├── 2820_001_result.json
│   │   └── picked_crop_*.png
│   └── ...
├── reports/
│   ├── YYYYMMDD/           # 按日期组织的报告
│   │   ├── line_mapping_report_*.md
│   │   ├── line_mapping_report_*.csv
│   │   └── line_mapping_data_*.json
│   └── excel_output/       # Excel审核报告
│       └── YYYYMMDD_TaskID_vX.xlsx
├── config/
│   ├── database.py         # 数据库配置
│   └── paths.py           # 路径配置管理
└── ...
```

## 配置管理

### 路径配置类 (config/paths.py)

```python
from config.paths import path_config

# 获取各种路径
input_dir = path_config.input_pdfs_dir
reports_dir = path_config.reports_dir
excel_dir = path_config.excel_output_dir

# 确保目录存在
path_config.ensure_directories()
```

### 便捷函数

```python
from config.paths import (
    get_input_pdf_path,
    get_json_result_path,
    get_report_paths,
    get_excel_output_dir,
    ensure_all_directories
)

# 使用示例
pdf_path = get_input_pdf_path("2820_001.pdf")
json_path = get_json_result_path("2820_001")
report_paths = get_report_paths("task_123")
excel_dir = get_excel_output_dir()
```

## 迁移完成的功能

### ✅ 已更新的文件

1. **api/task_review_handler.py**
   - 移除硬编码路径: `D:\File\AI\TAWA\data\inbox\Input`
   - 使用配置路径: `get_excel_output_dir()`

2. **simple_line_mapping_generator.py**
   - 移除硬编码路径: `D:\File\AI\TAWA-main\reports\YYYYMMDD`
   - 使用配置路径: `get_report_paths()`

3. **line_mapping_report_generator.py**
   - 移除硬编码路径: `D:\File\AI\TAWA-main\input_pdfs\processed\2820_001.pdf`
   - 使用配置路径: `get_input_pdf_path()`

### ✅ 新增的配置管理

1. **config/paths.py** - 路径配置管理类
   - 集中管理所有路径配置
   - 自动创建必要目录
   - 提供便捷函数接口

2. **PATH_MAPPING_GUIDE.md** - 路径映射文档
   - 详细说明路径迁移
   - 提供使用指南

## 优势

### 1. 项目自包含
- 所有文件都保存在TAWA-main项目内
- 不依赖外部目录结构
- 便于项目迁移和部署

### 2. 配置集中管理
- 所有路径配置在一个文件中
- 易于维护和修改
- 避免硬编码路径

### 3. 自动目录创建
- 自动创建必要的目录结构
- 避免目录不存在的错误
- 提高系统稳定性

### 4. 跨平台兼容
- 使用Path对象处理路径
- 自动适配不同操作系统
- 提高代码可移植性

## 使用说明

### 运行脚本
所有脚本现在都使用相对路径，可以在任何位置运行：

```bash
# 在TAWA-main目录下运行
python simple_line_mapping_generator.py
python line_mapping_report_generator.py
```

### 自定义路径
如果需要自定义路径，可以修改 `config/paths.py` 中的配置：

```python
# 修改基础目录
path_config = PathConfig(base_dir="/your/custom/path")

# 或者直接修改路径配置类
class CustomPathConfig(PathConfig):
    @property
    def reports_dir(self) -> Path:
        return self.base_dir / "custom_reports"
```

## 注意事项

1. **备份重要数据**: 迁移前请备份重要文件
2. **测试功能**: 迁移后请测试所有功能是否正常
3. **更新文档**: 如有自定义配置，请更新相关文档
4. **权限检查**: 确保有足够的文件系统权限

## 总结

通过这次路径重构，TAWA项目现在：
- ✅ 完全自包含，不依赖外部目录
- ✅ 使用集中化的路径配置管理
- ✅ 提供灵活的路径自定义选项
- ✅ 提高了代码的可维护性和可移植性

所有外部路径引用已被移除，项目现在使用统一的内部路径管理系统。
