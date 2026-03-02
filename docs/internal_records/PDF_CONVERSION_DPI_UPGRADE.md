# PDF转图像DPI升级方案

## 修改日期
2025-10-08

## 当前问题
原始配置使用 `Matrix(2.0, 2.0)` ≈ 144 DPI，清晰度不足，影响OCR准确性。

## 解决方案对比

### ✅ 方案1：提高PyMuPDF缩放（已实施）

**修改位置:** `form_recognizer.py` 第456行

**修改内容:**
```python
# 原本
mat = fitz.Matrix(2.0, 2.0)  # 2x zoom (equivalent to ~144 DPI)

# 现在
mat = fitz.Matrix(4.0, 4.0)  # 4x zoom (equivalent to ~288 DPI)
```

**优势:**
- ✅ **无外部依赖**: 不需要安装Poppler
- ✅ **Windows兼容性好**: 无需配置环境变量
- ✅ **速度快**: 直接处理PDF，无中间转换
- ✅ **文件体积可控**: 仅处理需要的页面
- ✅ **一行代码修改**: 简单直接

**劣势:**
- ⚠️ 对复杂PDF支持不如pdf2image
- ⚠️ 某些特殊PDF可能渲染不完整

**DPI等效对照表:**
```
Matrix(1.0, 1.0) ≈  72 DPI  ❌ 不清晰
Matrix(2.0, 2.0) ≈ 144 DPI  ⚠️ 较清晰（原配置）
Matrix(3.0, 3.0) ≈ 216 DPI  ✅ 清晰
Matrix(4.0, 4.0) ≈ 288 DPI  ✅ 高清（当前配置）
Matrix(5.0, 5.0) ≈ 360 DPI  ⚠️ 超清但文件大
```

---

### 🔄 方案2：优先pdf2image（备用方案）

**实现代码:** 见 `convert_pdf_alternative.py`

**策略流程:**
```
尝试 pdf2image(dpi=300)
    ├─ 成功 → 返回300 DPI图像 ✅
    └─ 失败 → 回退到 PyMuPDF(4x zoom ~288 DPI)
```

**优势:**
- ✅ **标准300 DPI**: 精确达到OCR推荐标准
- ✅ **PDF兼容性更好**: Poppler渲染引擎更强大
- ✅ **色彩还原准确**: 适合复杂排版

**劣势:**
- ❌ **需要Poppler**: Windows需手动安装和配置
- ❌ **环境配置复杂**: 需设置PATH环境变量
- ❌ **内存占用大**: 高DPI图像占用更多内存
- ❌ **速度较慢**: 需要外部进程调用

---

## 性能对比

| 指标 | 方案1 (PyMuPDF 4x) | 方案2 (pdf2image 300DPI) |
|------|-------------------|-------------------------|
| **DPI** | ~288 | 300 |
| **清晰度** | ⭐⭐⭐⭐☆ | ⭐⭐⭐⭐⭐ |
| **速度** | 快 🚀 | 中等 🏃 |
| **内存** | 中等 💾 | 高 💾💾 |
| **依赖** | 无 ✅ | Poppler ⚠️ |
| **Windows兼容** | 优秀 ✅ | 需配置 ⚠️ |
| **PDF兼容** | 良好 👍 | 优秀 👍👍 |

---

## 测试建议

### 测试案例1: 标准仓库票据
```python
# 测试清晰度是否满足OCR需求
pdf_path = "test_warehouse_ticket.pdf"
images = recognizer.convert_pdf_to_images(pdf_path)
print(f"Image size: {images[0].size}")  # 应该明显大于原来
print(f"Expected size: ~4x larger than before")
```

### 测试案例2: 复杂手写内容
```python
# 测试手写数字识别准确率
# 对比288 DPI vs 144 DPI的OCR结果
```

### 测试案例3: 性能测试
```python
import time
start = time.time()
images = recognizer.convert_pdf_to_images(pdf_path)
duration = time.time() - start
print(f"Conversion time: {duration:.2f}s")
# 预期: 4x zoom会比2x zoom慢2-3倍（因为像素数增加16倍）
```

---

## 实施步骤

### 当前已实施（方案1）
1. ✅ 修改 `Matrix(2.0, 2.0)` → `Matrix(4.0, 4.0)`
2. ✅ 更新日志输出 "~288 DPI"
3. ⚠️ 待测试实际效果

### 如需切换到方案2
1. 替换 `convert_pdf_to_images` 方法为 `convert_pdf_alternative.py` 中的版本
2. 确保安装 Poppler:
   ```bash
   # Windows
   # 下载: https://github.com/oschwartz10612/poppler-windows/releases
   # 解压到: C:\Program Files\poppler
   # 添加到PATH: C:\Program Files\poppler\Library\bin
   ```
3. 验证 pdf2image 可用:
   ```python
   from pdf2image import convert_from_path
   convert_from_path("test.pdf", dpi=300)
   ```

---

## 预期改进

### OCR准确率提升
- **数字识别**: 144 DPI → 288 DPI 预期提升 10-15%
- **手写识别**: 预期提升 15-25%（高DPI对手写特别有效）
- **模糊票据**: 预期提升 20-30%

### 文件大小影响
```
示例: 单页PDF
- 144 DPI: ~500 KB
- 288 DPI: ~2 MB (4倍)
- 300 DPI: ~2.2 MB
```

### 处理时间影响
```
示例: 10页PDF
- 144 DPI: ~5秒
- 288 DPI: ~12秒 (2.4倍)
- 300 DPI: ~15秒
```

---

## 回滚方案

如果发现性能问题或内存不足，可以回滚：

```python
# 回滚到原始配置
mat = fitz.Matrix(2.0, 2.0)  # 144 DPI

# 或折中方案
mat = fitz.Matrix(3.0, 3.0)  # 216 DPI (平衡点)
```

---

## 推荐配置

### 生产环境（推荐）
```python
mat = fitz.Matrix(4.0, 4.0)  # 288 DPI
# 理由: 无外部依赖，清晰度足够，Windows兼容好
```

### 高精度需求
```python
# 优先 pdf2image(dpi=300)
# 回退 PyMuPDF Matrix(4.0, 4.0)
```

### 低配置服务器
```python
mat = fitz.Matrix(3.0, 3.0)  # 216 DPI
# 理由: 内存占用少，速度快，清晰度可接受
```

---

## 相关配置

### Tesseract OCR配置
确保Tesseract也配置为高DPI模式:
```python
# form_recognizer.py 第13行
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# OCR配置（已在代码中）
custom_config = r'--oem 3 --psm 6 ...'  # PSM 6 适合高DPI图像
```

### Gemini API图像质量
高DPI图像会提升Gemini的识别准确率，但会增加API调用时间和成本：
```python
# 当前实现会自动处理高DPI图像
image.save(buffer, format="JPEG", quality=95)  # 可考虑调整quality
```

---

## 监控指标

实施后需监控:
1. ✅ OCR准确率变化
2. ✅ 处理时间变化
3. ✅ 内存使用峰值
4. ✅ 磁盘空间占用
5. ✅ Gemini API成本变化

---

**实施状态:** ✅ 方案1已完成  
**待测试:** 实际票据OCR准确率  
**备用方案:** convert_pdf_alternative.py  
**负责人:** AI Assistant  
**审核日期:** 2025-10-08

