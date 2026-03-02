# 回归修复方案

## 🎯 核心问题总结

基于回归分析，发现以下关键问题会导致重复/覆盖/错位：

### 1. **重复分配问题** - 已修复 ✅
- **位置**: `attachImagesByRow` 函数
- **状态**: 通过 `usedCropIds` Set 和优先级排序已解决

### 2. **覆盖写入问题** - 需要修复 🚨
- **位置**: 行 304-313 (数据加载时重复映射)
- **影响**: 用户手动调整的图片映射会被覆盖

### 3. **错位问题** - 需要修复 🚨  
- **位置**: 行 427-436, 456-462 (图片移动操作)
- **影响**: 原地修改数组但没有更新元数据

### 4. **跨页状态污染** - 需要修复 🚨
- **位置**: 行 227-228 (全局状态管理)
- **影响**: 页面切换时状态可能相互影响

## 🛠️ 具体修复方案

### 修复1: 防止数据加载时重复映射

**问题代码** (行 304-313):
```typescript
// ⚠️ 每次加载都重新映射，覆盖用户调整
const copiedPagesData = result.pages_data.map(page => ({
  ...page,
  Items: attachImagesByRow(page.Items.map(item => ({ ...item })))
}));
setEditedPagesData(copiedPagesData);
```

**修复方案**:
```typescript
// ✅ 只在首次加载时映射，避免覆盖用户调整
const [hasAppliedInitialMapping, setHasAppliedInitialMapping] = useState(false);

useEffect(() => {
  if (result && !hasAppliedInitialMapping) {
    const copiedPagesData = result.pages_data.map(page => ({
      ...page,
      Items: attachImagesByRow(page.Items.map(item => ({ ...item })))
    }));
    setEditedPagesData(copiedPagesData);
    setOriginalPagesData(result.pages_data.map(page => ({
      ...page,
      Items: attachImagesByRow(page.Items.map(item => ({ ...item })))
    })));
    setHasAppliedInitialMapping(true);
  }
}, [result, hasAppliedInitialMapping]);
```

### 修复2: 图片移动操作的元数据同步

**问题代码** (行 427-436):
```typescript
// ⚠️ 原地修改但没有更新元数据
items[itemIndex].PickedImage = items[itemIndex - 1].PickedImage;
items[itemIndex].PickedImageMeta = items[itemIndex - 1].PickedImageMeta;
items[itemIndex - 1].PickedImage = tempImage;
items[itemIndex - 1].PickedImageMeta = tempMeta;
```

**修复方案**:
```typescript
// ✅ 创建新数组，同步更新元数据
const handleMoveImageUp = async (itemIndex: number) => {
  if (itemIndex === 0) return;
  
  const pageIndex = currentPage - 1;
  const newPagesData = [...editedPagesData];
  const newItems = [...newPagesData[pageIndex].Items]; // 创建新数组
  
  // 交换图片和元数据，同时更新 original_row_index
  const itemA = newItems[itemIndex];
  const itemB = newItems[itemIndex - 1];
  
  newItems[itemIndex] = {
    ...itemB,
    PickedImageMeta: itemB.PickedImageMeta ? {
      ...itemB.PickedImageMeta,
      original_row_index: itemIndex
    } : null
  };
  
  newItems[itemIndex - 1] = {
    ...itemA,
    PickedImageMeta: itemA.PickedImageMeta ? {
      ...itemA.PickedImageMeta,
      original_row_index: itemIndex - 1
    } : null
  };
  
  newPagesData[pageIndex] = { ...newPagesData[pageIndex], Items: newItems };
  setEditedPagesData(newPagesData);
  setHasUnsavedChanges(true);
  
  await updateAndPersistBindings(currentPage);
};
```

### 修复3: 页面级别状态隔离

**问题代码** (行 227-228):
```typescript
// ⚠️ 全局状态，页面间可能相互影响
const [editedPagesData, setEditedPagesData] = useState<PageData[]>([]);
const [originalPagesData, setOriginalPagesData] = useState<PageData[]>([]);
```

**修复方案**:
```typescript
// ✅ 添加页面级别的图片映射缓存
const [pageImageMappings, setPageImageMappings] = useState<Record<number, ItemType[]>>({});
const [pageImageMappingsApplied, setPageImageMappingsApplied] = useState<Set<number>>(new Set());

// 页面切换时检查是否需要应用映射
useEffect(() => {
  if (editedPagesData.length > 0 && !pageImageMappingsApplied.has(currentPage)) {
    const currentPageData = editedPagesData[currentPage - 1];
    if (currentPageData && currentPageData.Items) {
      const mappedItems = attachImagesByRow(currentPageData.Items);
      setPageImageMappings(prev => ({
        ...prev,
        [currentPage]: mappedItems
      }));
      setPageImageMappingsApplied(prev => new Set([...prev, currentPage]));
    }
  }
}, [currentPage, editedPagesData, pageImageMappingsApplied]);

// 使用页面级别的映射数据
const currentPageData = pageImageMappings[currentPage] ? 
  { ...editedPagesData[currentPage - 1], Items: pageImageMappings[currentPage] } : 
  editedPagesData[currentPage - 1];
```

### 修复4: 优化图片绑定持久化

**问题代码** (行 472-493):
```typescript
// ⚠️ 基于当前索引，可能不准确
const bindings: Record<string, number> = {};
items.forEach((item, index) => {
  if (item.PickedImageMeta?.crop_id) {
    bindings[item.PickedImageMeta.crop_id] = index;
  }
});
```

**修复方案**:
```typescript
// ✅ 基于 original_row_index 而不是当前索引
const updateAndPersistBindings = async (page: number) => {
  if (!taskId) return;
  
  const pageIndex = page - 1;
  const items = editedPagesData[pageIndex]?.Items || [];
  
  const bindings: Record<string, number> = {};
  items.forEach((item, index) => {
    if (item.PickedImageMeta?.crop_id && item.PickedImageMeta?.original_row_index !== undefined) {
      // 使用 original_row_index 而不是当前索引
      bindings[item.PickedImageMeta.crop_id] = item.PickedImageMeta.original_row_index;
    }
  });
  
  try {
    await apiService.updateImageBindings(taskId, page, bindings);
    console.log(`✅ Image bindings persisted for page ${page}`);
  } catch (error) {
    console.error('Failed to persist image bindings:', error);
    message.error('Failed to save image bindings');
  }
};
```

## 📋 修复实施计划

### 阶段1: 紧急修复 (P0)
1. **修复数据加载重复映射** - 防止覆盖用户调整
2. **修复图片移动元数据同步** - 确保数据一致性

### 阶段2: 优化改进 (P1)  
3. **添加页面级状态隔离** - 防止跨页污染
4. **优化绑定持久化逻辑** - 提高准确性

### 阶段3: 测试验证 (P2)
5. **回归测试** - 验证修复效果
6. **性能测试** - 确保没有性能回归

## 🧪 测试用例

### 测试1: 重复分配验证
```typescript
// 模拟多个相同 original_row_index 的情况
const testItems = [
  { PickedImage: "img1", PickedImageMeta: { crop_id: "crop1", original_row_index: 0 } },
  { PickedImage: "img2", PickedImageMeta: { crop_id: "crop2", original_row_index: 0 } }, // 重复索引
];
const result = attachImagesByRow(testItems);
// 验证：只有一个图片被分配，另一个被跳过
```

### 测试2: 覆盖写入验证
```typescript
// 模拟用户手动调整后重新加载数据
// 验证：用户调整不会被覆盖
```

### 测试3: 跨页状态验证
```typescript
// 模拟页面切换操作
// 验证：页面间状态相互独立
```

## 📊 预期效果

修复后的系统应该能够：
- ✅ **零重复分配**: 每个crop只分配给一个row
- ✅ **保留用户调整**: 手动修改不会被自动覆盖
- ✅ **状态隔离**: 页面间相互独立
- ✅ **数据一致性**: 元数据与显示内容同步

---

**总结**: 通过以上修复方案，可以彻底解决图片映射的重复/覆盖/错位问题，同时保持系统的稳定性和用户体验。
