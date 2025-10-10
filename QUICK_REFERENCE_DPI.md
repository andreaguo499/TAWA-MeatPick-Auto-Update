# 📊 PDF DPI 升级快速参考

## ✅ 已实施修改

### 核心修改
```python
# form_recognizer.py 第456行
mat = fitz.Matrix(4.0, 4.0)  # 144 DPI → 288 DPI
```

### 效果对比
| 参数 | 修改前 | 修改后 | 提升 |
|------|-------|--------|------|
| **DPI** | ~144 | ~288 | **2倍** |
| **清晰度** | 中等 | 高清 | **↑↑** |
| **文件大小** | 基准 | ~4倍 | ⚠️ |
| **处理时间** | 基准 | ~2-3倍 | ⚠️ |
| **OCR准确率** | 基准 | 预期+10-25% | **✅** |

---

## 🎯 DPI速查表

```
Matrix(1.0) →  72 DPI  ❌ 太模糊
Matrix(2.0) → 144 DPI  ⚠️ 较清晰（原配置）
Matrix(3.0) → 216 DPI  ✅ 清晰
Matrix(4.0) → 288 DPI  ✅ 高清（当前）
Matrix(5.0) → 360 DPI  ⚠️ 超清（过度）
```

---

## 🔧 如需调整

### 提高到极致清晰（300+ DPI）
```python
# 方案A: PyMuPDF更高倍数
mat = fitz.Matrix(4.2, 4.2)  # ≈302 DPI

# 方案B: 使用pdf2image
images = convert_from_path(pdf_path, dpi=300)
```

### 降低内存占用（折中方案）
```python
mat = fitz.Matrix(3.0, 3.0)  # 216 DPI
# 清晰度足够，内存占用减少56%
```

### 回滚到原始配置
```python
mat = fitz.Matrix(2.0, 2.0)  # 144 DPI
```

---

## 📈 预期改进

### OCR识别率
- ✅ 印刷数字: +10-15%
- ✅ 手写数字: +15-25%
- ✅ 模糊文本: +20-30%

### 资源消耗
- ⚠️ 内存: +300%
- ⚠️ 处理时间: +150-200%
- ⚠️ 磁盘: +300%

---

## 🧪 测试命令

```python
# 测试图像尺寸
images = recognizer.convert_pdf_to_images("test.pdf")
print(f"Size: {images[0].size}")  # 应该是原来的2倍（宽×高）

# 测试处理时间
import time
start = time.time()
images = recognizer.convert_pdf_to_images("test.pdf")
print(f"Time: {time.time() - start:.2f}s")

# 测试OCR效果
from PIL import Image
ocr_result = pytesseract.image_to_string(images[0])
print(ocr_result)
```

---

## 📚 相关文件

- **详细文档**: `PDF_CONVERSION_DPI_UPGRADE.md`
- **备用方案**: `convert_pdf_alternative.py`
- **主代码**: `form_recognizer.py` (第436-482行)

---

**修改日期:** 2025-10-08  
**状态:** ✅ 已完成  
**建议:** 🧪 需实测验证

