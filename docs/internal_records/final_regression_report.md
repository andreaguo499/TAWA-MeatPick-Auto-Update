# 回归报告：图片映射重复/覆盖/错位问题

## 📋 分析范围
- **目标文件**: `frontend/src/components/TaskDetailView.tsx`
- **相关文件**: `frontend/src/services/api.ts`
- **分析重点**: 原地变更、覆盖写入、跨页状态复用

## 🔍 静态代码分析结果

### 1. 原地变更与覆盖写入检测

#### 🚨 **IN-PLACE-MUTATION 原地修改**

**文件**: `frontend/src/components/TaskDetailView.tsx`

**行 114**: 排序操作
```typescript
validAssignments.sort((a, b) => a.priority - b.priority);
```
**标记类型**: IN-PLACE-MUTATION  
**影响**: 可能影响原始数据引用，导致意外的状态变更

**行 433-436**: 图片上移操作 - 原地修改数组
```typescript
items[itemIndex].PickedImage = items[itemIndex - 1].PickedImage;
items[itemIndex].PickedImageMeta = items[itemIndex - 1].PickedImageMeta;
items[itemIndex - 1].PickedImage = tempImage;
items[itemIndex - 1].PickedImageMeta = tempMeta;
```
**标记类型**: IN-PLACE-MUTATION  
**影响**: 直接修改数组元素，可能导致状态不一致和错位

**行 459-462**: 图片下移操作 - 原地修改数组
```typescript
newItems[itemIndex].PickedImage = newItems[itemIndex + 1].PickedImage;
newItems[itemIndex].PickedImageMeta = newItems[itemIndex + 1].PickedImageMeta;
newItems[itemIndex + 1].PickedImage = tempImage;
newItems[itemIndex + 1].PickedImageMeta = tempMeta;
```
**标记类型**: IN-PLACE-MUTATION  
**影响**: 直接修改数组元素，可能导致状态不一致和错位

#### 🚨 **OVERWRITE 覆盖写入**

**行 306**: 数据加载时重复映射
```typescript
Items: attachImagesByRow(page.Items.map(item => ({ ...item })))
```
**标记类型**: OVERWRITE  
**影响**: 每次加载都重新映射，可能覆盖用户的手动调整

**行 312**: 原始数据也应用重新映射
```typescript
Items: attachImagesByRow(page.Items.map(item => ({ ...item })))
```
**标记类型**: OVERWRITE  
**影响**: 原始数据被修改，可能导致对比逻辑失效

### 2. 跨页状态复用检测

#### 🚨 **CROSS-PAGE-STATE 跨页状态污染**

**行 227-228**: 全局状态管理
```typescript
const [editedPagesData, setEditedPagesData] = useState<PageData[]>([]);
const [originalPagesData, setOriginalPagesData] = useState<PageData[]>([]);
```
**标记类型**: CROSS-PAGE-STATE  
**影响**: 全局状态包含所有页面数据，页面间可能相互影响

**行 229**: 当前页面状态
```typescript
const [currentPage, setCurrentPage] = useState(1);
```
**标记类型**: CROSS-PAGE-STATE  
**影响**: 页面切换时没有重新应用图片映射，可能导致状态错位

**行 596**: 直接索引访问
```typescript
const currentPageData = editedPagesData[currentPage - 1];
```
**标记类型**: CROSS-PAGE-STATE  
**影响**: 直接索引访问，如果页面顺序改变可能导致错位

**行 1011**: 不稳定的rowKey
```typescript
rowKey={(record) => `${currentPage}-${record.Item || Math.random()}`}
```
**标记类型**: UNSTABLE-KEY  
**影响**: 使用Math.random()可能导致React渲染不稳定

### 3. 状态管理相关检测

#### 🔄 **状态声明 (行 223-233)**
```typescript
const [task, setTask] = useState<TaskData | null>(null);
const [loading, setLoading] = useState(true);
const [isSubmitting, setIsSubmitting] = useState(false);
const [comments, setComments] = useState('');
const [editedPagesData, setEditedPagesData] = useState<PageData[]>([]);
const [originalPagesData, setOriginalPagesData] = useState<PageData[]>([]);
const [currentPage, setCurrentPage] = useState(1);
const [pdfData, setPdfData] = useState<Uint8Array | null>(null);
const [hasUnsavedChanges, setHasUnsavedChanges] = useState(false);
const [showLeaveConfirm, setShowLeaveConfirm] = useState(false);
```
**标记类型**: CROSS-PAGE-STATE  
**影响**: 多个状态变量，缺少页面级别的隔离

### 4. 页面相关操作检测

#### 🔄 **页面切换相关代码**
- **行 360-362**: `handlePageChange` - 页面切换处理
- **行 390, 400, 425, 447**: 多处使用 `currentPage - 1` 计算页面索引
- **行 442, 468**: `updateAndPersistBindings(currentPage)` - 绑定持久化

**标记类型**: CROSS-PAGE-STATE  
**影响**: 页面切换时没有重新验证和同步图片映射状态

### 5. API服务检测

#### ✅ **API服务文件分析**
**文件**: `frontend/src/services/api.ts`

**行 10-15**: PickedImageMeta接口定义
```typescript
export interface PickedImageMeta {
  image: string;
  crop_id: string;
  bbox_y?: number;
  original_row_index: number;
}
```

**行 30-31**: Items接口中的图片字段
```typescript
PickedImage?: string;  // Base64 encoded handwritten quantity image
PickedImageMeta?: PickedImageMeta | null;  // Metadata for image rebinding
```

**标记类型**: 无风险  
**影响**: 接口定义正确，无状态管理问题

## 📊 问题汇总表

| 文件路径 | 行号 | 标记类型 | 影响 | 风险等级 |
|---------|------|---------|------|---------|
| TaskDetailView.tsx | 114 | IN-PLACE-MUTATION | 排序影响原始数据 | 🟡 中 |
| TaskDetailView.tsx | 306 | OVERWRITE | 覆盖用户调整 | 🔴 高 |
| TaskDetailView.tsx | 312 | OVERWRITE | 原始数据被修改 | 🔴 高 |
| TaskDetailView.tsx | 433-436 | IN-PLACE-MUTATION | 数组原地修改 | 🔴 高 |
| TaskDetailView.tsx | 459-462 | IN-PLACE-MUTATION | 数组原地修改 | 🔴 高 |
| TaskDetailView.tsx | 227-228 | CROSS-PAGE-STATE | 全局状态污染 | 🟡 中 |
| TaskDetailView.tsx | 229 | CROSS-PAGE-STATE | 页面状态管理 | 🟡 中 |
| TaskDetailView.tsx | 596 | CROSS-PAGE-STATE | 直接索引访问 | 🟡 中 |
| TaskDetailView.tsx | 1011 | UNSTABLE-KEY | React渲染不稳定 | 🟡 中 |

## 🎯 关键发现

### 1. **重复分配问题** ✅ 已修复
- `attachImagesByRow` 函数通过 `usedCropIds` Set 和优先级排序已解决

### 2. **覆盖写入问题** 🚨 需要修复
- **行 306, 312**: 每次数据加载都重新映射，覆盖用户调整
- **影响**: 用户的手动图片调整会被自动覆盖

### 3. **错位问题** 🚨 需要修复  
- **行 433-436, 459-462**: 原地修改数组但没有更新元数据
- **影响**: 图片移动后 `original_row_index` 与显示位置不匹配

### 4. **跨页状态污染** 🚨 需要修复
- **行 227-228, 596**: 全局状态管理，页面间没有隔离
- **影响**: 页面切换时状态可能相互影响

## 🛠️ 修复建议优先级

### P0 (立即修复)
1. **防止数据加载时重复映射** (行 306, 312)
2. **修复图片移动操作的元数据同步** (行 433-436, 459-462)

### P1 (优化改进)
3. **添加页面级状态隔离** (行 227-228, 596)
4. **修复不稳定的rowKey** (行 1011)

### P2 (性能优化)
5. **优化排序操作** (行 114)

---

**结论**: 当前代码存在多处原地修改和状态污染问题，主要风险集中在数据覆盖和跨页状态管理上，需要立即修复以避免用户体验问题。
