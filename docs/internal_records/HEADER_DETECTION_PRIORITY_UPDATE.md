# 表头定位优先级修改说明

## 修改日期
2025-10-08

## 修改目标
将 "Qty Picked" 表头定位策略改为优先使用 `find_and_draw_header()`，失败时才回退到 `ocr_last_word_bbox()`。

## 核心改动

### 1. 修改表头定位逻辑 (第883-897行)

**修改前:**
```python
try:
    # x2, y2, w2, h2 = self.find_and_draw_header(image, "Qty Picked")
    box1 = ocr_last_word_bbox(image, 'Qty')
    box2 = ocr_last_word_bbox(image, 'Picked')
    x2, y2, w2, h2 = [box1[0], box1[1], box2[2]-box1[0], box2[3]-box1[1]]
```

**修改后:**
```python
try:
    # Priority 1: Use find_and_draw_header (has dual-word same-line pairing logic)
    try:
        x2, y2, w2, h2 = self.find_and_draw_header(image, "Qty Picked")
        print(f"✅ 'Qty Picked' header found using find_and_draw_header: ({x2}, {y2}, {w2}, {h2})")
    except Exception as e:
        # Priority 2: Fallback to ocr_last_word_bbox
        print(f"⚠️ find_and_draw_header failed for 'Qty Picked': {e}")
        print(f"🔄 Falling back to ocr_last_word_bbox method...")
        box1 = ocr_last_word_bbox(image, 'Qty')
        box2 = ocr_last_word_bbox(image, 'Picked')
        if box1 is None or box2 is None:
            raise ValueError("Both methods failed to locate 'Qty Picked' header")
        x2, y2, w2, h2 = [box1[0], box1[1], box2[2]-box1[0], box2[3]-box1[1]]
        print(f"✅ 'Qty Picked' header found using ocr_last_word_bbox: ({x2}, {y2}, {w2}, {h2})")
```

### 2. 增强 `_find_header_bbox` 异常处理 (第380-384行)

**修改前:**
```python
                if best_pair:
                    qty_box, picked_box = best_pair
                    # ... return logic ...
        except Exception as e:
            print(f"Warning: finding header failed: {e}")
```

**修改后:**
```python
                if best_pair:
                    qty_box, picked_box = best_pair
                    # ... return logic ...
            
            # If no header found, raise exception
            raise ValueError(f"Could not locate header '{header_text}' in image")
        except Exception as e:
            print(f"Warning: finding header failed: {e}")
            raise  # Re-raise the exception to trigger fallback
```

## 逻辑流程

```
开始定位 "Qty Picked" 表头
    ↓
┌─────────────────────────────────────┐
│ 优先级1: find_and_draw_header      │
│ - 双词同行配对逻辑                  │
│ - 墨水边缘精确定位                  │
│ - 绘制绿色标注框                    │
└─────────────────────────────────────┘
    ↓
  成功? ──→ Yes ──→ 返回 (x2, y2, w2, h2)
    ↓
   No
    ↓
┌─────────────────────────────────────┐
│ 优先级2: ocr_last_word_bbox        │
│ - 分别查找 'Qty' 和 'Picked'        │
│ - 取最右侧匹配项                    │
│ - 合并为一个bbox                    │
└─────────────────────────────────────┘
    ↓
  成功? ──→ Yes ──→ 返回 (x2, y2, w2, h2)
    ↓
   No
    ↓
抛出异常: "Both methods failed"
```

## 优势对比

### `find_and_draw_header` 的优势 ✅

1. **双词同行配对**: 专门处理 "Qty Picked" 这种两个词的表头
   ```python
   # 优先查找同一OCR块中包含两个词的情况
   if header_tokens[0] in text_lc and header_tokens[1] in text_lc:
       return x, y, w, h
   ```

2. **智能配对逻辑**: 如果两词不在同一块，会配对同一行的候选项
   ```python
   # 查找y坐标相近的"Qty"和"Picked"（dy < 20像素）
   if dy < min_dist and dy < 20:
       best_pair = (qty_box, picked_box)
   ```

3. **墨水边缘精确定位**: 通过检测实际墨水位置微调边界
   ```python
   refined_x = self._find_left_edge_by_ink(image, (x, y, w, h))
   ```

4. **视觉调试**: 绘制绿色标注框，便于验证
   ```python
   cv2.rectangle(cv_img, (refined_x, y), (refined_x + refined_w, y + h), (0, 255, 0), 2)
   ```

### `ocr_last_word_bbox` 的特点 ⚠️

1. **独立词查找**: 分别查找 'Qty' 和 'Picked'
   - ✅ 简单直接
   - ❌ 可能匹配到其他位置的"Qty"（如"Qty Order"）

2. **取最右侧**: 取最右边的匹配项
   - ✅ 适合"Qty Picked"在右侧的布局
   - ❌ 如果有多个"Qty"可能定位错误

3. **手动合并**: 需要手动合并两个bbox
   - ⚠️ 可能不够精确

## 示例输出

### 场景1: find_and_draw_header 成功
```
📄 Processing page 1...
✅ 'Qty Picked' header found using find_and_draw_header: (1245, 156, 187, 28)
🐞 DEBUG detect_table_grid: header_bbox=(1245, 156, 187, 28)
```

### 场景2: 回退到 ocr_last_word_bbox
```
📄 Processing page 1...
⚠️ find_and_draw_header failed for 'Qty Picked': Could not locate header 'Qty Picked' in image
🔄 Falling back to ocr_last_word_bbox method...
1250
1287
✅ 'Qty Picked' header found using ocr_last_word_bbox: (1250, 158, 37, 25)
```

### 场景3: 两种方法都失败
```
📄 Processing page 1...
⚠️ find_and_draw_header failed for 'Qty Picked': Could not locate header 'Qty Picked' in image
🔄 Falling back to ocr_last_word_bbox method...
❌ Error finding header: Both methods failed to locate 'Qty Picked' header
```

## 测试建议

### 测试案例1: 标准表头
```python
# Qty Picked 在同一OCR块中
# 预期: find_and_draw_header 成功
# 输出: ✅ 'Qty Picked' header found using find_and_draw_header
```

### 测试案例2: 分离的表头
```python
# "Qty" 和 "Picked" 在不同OCR块中，但在同一行
# 预期: find_and_draw_header 通过配对逻辑成功
# 输出: ✅ 'Qty Picked' header found using find_and_draw_header
```

### 测试案例3: OCR识别失败
```python
# find_and_draw_header 无法识别表头
# 预期: 回退到 ocr_last_word_bbox
# 输出: ⚠️ ... 🔄 Falling back ... ✅ ... using ocr_last_word_bbox
```

### 测试案例4: 完全失败
```python
# 两种方法都无法识别
# 预期: 抛出异常，但程序继续处理（try-except包裹）
# 输出: ❌ Error finding header: Both methods failed
```

## 与 "Qty Order" 对比

为保持一致性，"Qty Order" 仍使用 `find_and_draw_header`:
```python
# 第873行
x1, y1, w1, h1 = self.find_and_draw_header(image, "Qty Order")
```

现在两个表头定位都使用相同的优先策略。

## 回滚方案

如果发现 `find_and_draw_header` 有问题，可以回滚：

```python
# 直接使用 ocr_last_word_bbox
box1 = ocr_last_word_bbox(image, 'Qty')
box2 = ocr_last_word_bbox(image, 'Picked')
x2, y2, w2, h2 = [box1[0], box1[1], box2[2]-box1[0], box2[3]-box1[1]]
```

## 影响范围

- ✅ `process_pdf()` 方法
- ✅ "Qty Picked" 表头定位
- ✅ `mask_brackets()` 调用（依赖准确的表头位置）
- ✅ `detect_table_grid()` 调用（依赖准确的表头位置）
- ✅ Picked列切图定位

## 预期改进

1. ✅ **更准确的表头定位**: 双词配对逻辑减少误匹配
2. ✅ **更精确的边界**: 墨水边缘检测提供像素级精度
3. ✅ **更好的调试体验**: 绿色标注框便于验证
4. ✅ **更强的鲁棒性**: 两级回退策略提高成功率

---

**实施状态:** ✅ 已完成  
**待验证:** 实际票据表头定位准确性  
**负责人:** AI Assistant  
**修改日期:** 2025-10-08

