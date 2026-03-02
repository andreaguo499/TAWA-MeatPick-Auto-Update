# 图片映射修复总结

## 问题描述
"第一张缺 → 整体上移一格"：当第一行没有裁剪图片时，其他行的图片会顺序补位，导致错位。

## 解决方案

### 1. 前端修复 (TaskDetailView.tsx)

#### 新增工具函数 `attachImagesByRow`
```typescript
function attachImagesByRow(items: ItemType[]): ItemType[] {
  const n = items.length;
  const imgs: (string | null)[] = Array(n).fill(null);

  // 根据 original_row_index 收集所有图片
  for (const it of items) {
    const img = it.PickedImage && it.PickedImage.length ? it.PickedImage : null;
    const idx = it.PickedImageMeta?.original_row_index;
    if (img && Number.isInteger(idx) && (idx as number) >= 0 && (idx as number) < n) {
      imgs[idx as number] = img;
    }
  }

  // 将图片重新分配到正确的行
  return items.map((it, i) => ({ ...it, PickedImage: imgs[i] ?? null }));
}
```

#### 数据加载时应用映射
```typescript
const copiedPagesData = result.pages_data.map(page => ({
  ...page,
  Items: attachImagesByRow(page.Items.map(item => ({ ...item })))
}));
```

#### 空图片显示
- 当 `PickedImage` 为空时，显示 "-"
- 不会拿下一张图片补位

### 2. 后端修复 (form_recognizer.py)

#### 以 Items 数量为驱动
```python
# 获取 Items 数量
num_items = len(llm_analysis.get('Items', []))
num_detected_rows = len(row_boxes2)

# 遍历所有 Items
for idx in range(num_items):
    if idx < num_detected_rows:
        # 正常裁剪
        # ... 裁剪逻辑 ...
        picked_crops_bboxes.append({
            "crop_id": f"page{page_num}_row{idx+1}",
            "bbox_y": int(top_final),
            "bbox_y_end": int(bot_final),
            "row_index": idx
        })
    else:
        # 没有检测到表格行，记录占位符
        picked_crops_bboxes.append({
            "crop_id": f"page{page_num}_row{idx+1}",
            "bbox_y": None,
            "bbox_y_end": None,
            "row_index": idx
        })
```

#### 添加日志统计
```python
num_items = len(llm_analysis.get('Items', []))
num_crops = len(picked_crops_bboxes)
num_missing = num_items - num_crops
print(f"📊 Page {page_num}: items={num_items}, crops={num_crops}, missing={num_missing}")
```

### 3. API 层修复 (task_review_handler.py)

#### 确保每个 Item 都有 PickedImageMeta
```python
# 即使没有图片，也要创建 metadata
if picked_image_data is None:
    picked_image_data = {
        "image": "",
        "crop_id": f"page{page_index + 1}_row{item_index + 1}",
        "bbox_y": None,
        "original_row_index": item_index
    }
```

#### 过滤占位符 bbox
```python
# 在 _build_row_image_mapping 中过滤掉 bbox_y 为 None 的占位符
if y_start is None or y_end is None:
    logger.debug(f"Skipping bbox with None coordinates: {bbox.get('crop_id')}")
    continue
```

#### 添加日志统计
```python
items_count = len(page_data["Items"])
crops_count = len(picked_crops_bboxes) if picked_crops_bboxes else 0
items_with_images = sum(1 for item in page_data["Items"] if item.get("PickedImage"))
missing_count = items_count - items_with_images

logger.info(f"📊 Page {page_index + 1}: items={items_count}, crops={crops_count}, missing={missing_count}")
```

## 验收标准 ✅

1. **Page 3 第一行显示 "-"**：如果第一行没有图片，显示 "-" 而不是下一张图片
2. **第 2/3/4 行图片与 PDF 一一对齐**：通过 `original_row_index` 确保对齐
3. **刷新后仍然正确**：每次加载都会重新应用映射
4. **Network/Response 里第一行为空不会导致错位**：
   - `Items[0].PickedImage == ""` 
   - `Items[0].PickedImageMeta: { original_row_index: 0 }`
5. **日志能看到 missing=1**：
   - 后端：`📊 Page 3: items=n, crops=k, missing=n-k`
   - API：`📊 Page 3: items=n, crops=k, missing=n-k`

## 关键改进

1. **驱动方式改变**：从"以裁剪数量为驱动"改为"以 Items 数量为驱动"
2. **占位符机制**：即使没有裁剪图片，也记录 `original_row_index`
3. **前端重映射**：根据 `original_row_index` 重新分配图片，不顺序补位
4. **日志透明化**：清楚地看到有多少行缺失图片

## 文件变更

- ✅ `frontend/src/components/TaskDetailView.tsx` - 添加 `attachImagesByRow` 函数
- ✅ `form_recognizer.py` - 以 Items 数量驱动裁剪循环
- ✅ `api/task_review_handler.py` - 确保每个 Item 都有 `PickedImageMeta`

