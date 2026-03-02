# 代码差异分析：修Page 3前后对比

## 🔍 关键改动点分析

### 1. **attachImagesByRow 函数 - 主要改动**

#### 修改前 (简化版本)
```typescript
function attachImagesByRow(items: ItemType[]): ItemType[] {
  const n = items.length;
  const imgs: (string | undefined)[] = Array(n).fill(undefined);

  // 简单的索引映射
  for (const it of items) {
    const img = it.PickedImage && it.PickedImage.length ? it.PickedImage : undefined;
    const idx = it.PickedImageMeta?.original_row_index;
    if (img && Number.isInteger(idx) && (idx as number) >= 0 && (idx as number) < n) {
      imgs[idx as number] = img;  // ⚠️ 可能覆盖
    }
  }

  return items.map((it, i) => ({ ...it, PickedImage: imgs[i] || "" }));
}
```

#### 修改后 (当前版本)
```typescript
function attachImagesByRow(items: ItemType[]): ItemType[] {
  const n = items.length;
  const imgs: (string | undefined)[] = Array(n).fill(undefined);
  const metaData: (PickedImageMeta | null)[] = Array(n).fill(null);  // ✅ 新增

  const usedCropIds = new Set<string>();  // ✅ 新增防重复
  const assignmentLog: string[] = [];     // ✅ 新增日志
  
  // ✅ 新增：第一遍收集有效分配
  const validAssignments: Array<{...}> = [];  // 行 85-91
  
  for (const it of items) {
    const img = it.PickedImage && it.PickedImage.length ? it.PickedImage : undefined;
    const meta = it.PickedImageMeta;
    const idx = meta?.original_row_index;
    
    if (img && Number.isInteger(idx) && (idx as number) >= 0 && (idx as number) < n) {
      const cropId = meta?.crop_id;
      if (cropId) {  // ✅ 新增crop_id检查
        const priority = extractNumberFromCropId(cropId, idx as number);  // ✅ 新增优先级
        validAssignments.push({...});
      }
    }
  }
  
  // ✅ 新增：按优先级排序
  validAssignments.sort((a, b) => a.priority - b.priority);  // 行 114
  
  // ✅ 新增：第二遍分配，确保唯一性
  for (const assignment of validAssignments) {
    const { rowIndex, image, meta, cropId } = assignment;
    
    // ✅ 新增：防重复检查
    if (usedCropIds.has(cropId)) {  // 行 121
      assignmentLog.push(`⚠️ Crop ${cropId} already used, skipping`);
      continue;
    }
    
    // ✅ 新增：防位置冲突
    if (imgs[rowIndex] !== undefined) {  // 行 127
      assignmentLog.push(`⚠️ Row ${rowIndex} already occupied, skipping crop ${cropId}`);
      continue;
    }
    
    imgs[rowIndex] = image;        // 行 133
    metaData[rowIndex] = meta;     // 行 134
    usedCropIds.add(cropId);       // 行 135
  }
  
  // ✅ 新增：第三遍处理非数字值
  for (let i = 0; i < items.length; i++) {  // 行 141-158
    // 处理空值、横线、斜线等非数字值
  }
  
  // ✅ 新增：验证和日志
  // 行 160-181: 详细的验证逻辑
  
  return items.map((it, i) => ({ 
    ...it, 
    PickedImage: imgs[i] || "",
    PickedImageMeta: metaData[i] || null  // ✅ 新增元数据返回
  }));
}
```

### 2. **新增辅助函数**

#### 非数字值检测函数 (行 191-207)
```typescript
function isNonNumericValue(value: string): boolean {
  if (!value || value.trim() === "") return true;
  
  const nonNumericPatterns = [
    /^[-_/\\|]+$/,  // 横线、斜线、竖线等
    /^[x×]+$/i,      // x或×标记
    /^[o○]+$/i,      // 圆圈标记
    /^[✓✔]+$/i,      // 勾选标记
    /^(null|empty|blank)$/i,  // 空值标记
    /^(checkmark|empty_with_line|x_mark)$/i,  // 特殊标记
  ];
  
  const trimmedValue = value.trim();
  return nonNumericPatterns.some(pattern => pattern.test(trimmedValue));
}
```

#### 优先级计算函数 (行 209-218)
```typescript
function extractNumberFromCropId(cropId: string, expectedIndex: number): number {
  const match = cropId.match(/(\d+)/);
  if (match) {
    const extractedNum = parseInt(match[1]);
    return Math.abs(extractedNum - expectedIndex);
  }
  return Infinity;
}
```

### 3. **状态管理改动**

#### 移除的状态 (行 233)
```typescript
// ❌ 移除：未使用的状态
// const [imageBindings, setImageBindings] = useState<Record<number, Record<string, number>>>({});
```

#### 保持不变的状态
```typescript
// ✅ 保持：核心状态管理
const [editedPagesData, setEditedPagesData] = useState<PageData[]>([]);
const [originalPagesData, setOriginalPagesData] = useState<PageData[]>([]);
const [currentPage, setCurrentPage] = useState(1);
```

### 4. **数据加载逻辑改动**

#### 修改前
```typescript
// 简单的数据设置
setEditedPagesData(result.pages_data);
setOriginalPagesData(result.pages_data);
```

#### 修改后 (行 304-313)
```typescript
// ✅ 新增：应用图片重新映射
const copiedPagesData = result.pages_data.map(page => ({
  ...page,
  Items: attachImagesByRow(page.Items.map(item => ({ ...item })))  // 深拷贝 + 重新映射
}));
setEditedPagesData(copiedPagesData);

// ✅ 新增：原始数据也应用映射
setOriginalPagesData(result.pages_data.map(page => ({
  ...page,
  Items: attachImagesByRow(page.Items.map(item => ({ ...item })))
})));
```

## 🚨 潜在问题点

### 1. **重复映射风险** (行 304-313)
```typescript
// ⚠️ 问题：每次加载都重新映射，可能覆盖用户调整
Items: attachImagesByRow(page.Items.map(item => ({ ...item })))
```

### 2. **原地修改风险** (行 427-436, 456-462)
```typescript
// ⚠️ 问题：直接修改数组元素，没有更新元数据
items[itemIndex].PickedImage = items[itemIndex - 1].PickedImage;
items[itemIndex].PickedImageMeta = items[itemIndex - 1].PickedImageMeta;
```

### 3. **状态污染风险** (行 227-228)
```typescript
// ⚠️ 问题：全局状态，页面间没有隔离
const [editedPagesData, setEditedPagesData] = useState<PageData[]>([]);
```

## 📊 改动影响评估

| 改动类型 | 影响范围 | 风险等级 | 预期效果 |
|---------|---------|---------|---------|
| 防重复逻辑 | 图片分配 | 🟢 低 | 减少重复分配 |
| 优先级排序 | 图片分配 | 🟡 中 | 改善匹配准确性 |
| 非数字值处理 | 数据完整性 | 🟢 低 | 保留更多信息 |
| 重复映射 | 用户调整 | 🔴 高 | 可能覆盖用户操作 |
| 原地修改 | 数据一致性 | 🔴 高 | 可能导致状态不一致 |

## 🎯 关键发现

1. **改进点**: 新的 `attachImagesByRow` 函数确实解决了重复分配问题
2. **新风险**: 每次数据加载都重新映射，可能覆盖用户的手动调整
3. **状态管理**: 缺少页面级别的状态隔离，可能导致跨页污染
4. **元数据**: 图片移动操作没有同步更新 `original_row_index`

## 🛠️ 建议修复优先级

1. **P0**: 修复数据加载时的重复映射问题
2. **P0**: 修复图片移动操作的元数据同步
3. **P1**: 添加页面级别的状态隔离
4. **P1**: 优化验证和日志逻辑
