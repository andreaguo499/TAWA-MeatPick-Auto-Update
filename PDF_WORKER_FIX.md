# PDF Worker 通信错误修复

## 问题描述
```
Cannot read properties of null (reading 'sendWithPromise')
TypeError: Cannot read properties of null (reading 'sendWithPromise')
    at WorkerTransport.getPage
```

## 根本原因
当直接传递 `{ data: pdfData }` 给 `Document` 组件时，每次 React 重新渲染都会创建一个新的对象引用，导致 pdf.js Worker 被重复初始化和销毁，造成通信错误。

## 解决方案

### 1. 导入 useMemo
```typescript
import React, { useState, useEffect, useMemo } from 'react';
```

### 2. 使用 useMemo 稳定 file 对象（⚠️ 必须在组件顶层）
```typescript
// ⚠️ 重要：必须在所有 early return 之前调用（React Hooks 规则）
const pdfFile = useMemo(() => {
  if (!pdfData) return null;
  return { data: pdfData };
}, [pdfData]);

// ... 其他函数定义 ...

// ✅ 现在可以安全地使用 early return
if (loading) {
  return <div>Loading...</div>;
}
```

### ⚠️ 常见错误
```typescript
// ❌ 错误：useMemo 在 early return 之后
if (loading) {
  return <div>Loading...</div>;
}

const pdfFile = useMemo(() => { ... }); // 违反 Hooks 规则！

// ✅ 正确：useMemo 在所有 early return 之前
const pdfFile = useMemo(() => { ... });

if (loading) {
  return <div>Loading...</div>;
}
```

### 3. 更新 Document 组件
```typescript
// 旧版本：每次渲染创建新对象
<Document file={{ data: pdfData }} />

// 新版本：使用稳定的引用
<Document file={pdfFile} />
```

### 4. 更新条件渲染
```typescript
// 旧版本
{!pdfData ? (
  <div>Error...</div>
) : (
  <Document ... />
)}

// 新版本
{!pdfFile ? (
  <div>Error...</div>
) : (
  <Document ... />
)}
```

## 关键点

### useMemo 的作用
- **稳定引用**：只有当 `pdfData` 改变时才重新创建 file 对象
- **避免重复初始化**：Worker 不会因为父组件重新渲染而重新初始化
- **性能优化**：减少不必要的对象创建

### 依赖数组
```typescript
useMemo(() => {
  // ...
}, [pdfData])  // 只依赖 pdfData
```

当 `pdfData` 不变时，`pdfFile` 保持相同的引用，Document 组件不会重新挂载 Worker。

## 修复效果

✅ Worker 通信正常
✅ PDF 页面加载正常
✅ 翻页功能正常
✅ 无 Worker 相关错误

## 文件变更

- ✅ `frontend/src/components/TaskDetailView.tsx`
  - 导入 `useMemo`
  - 添加 `pdfFile` memo
  - 更新 Document 组件使用 `pdfFile`
  - 更新条件渲染检查 `pdfFile`

## 相关文档

- [React useMemo](https://react.dev/reference/react/useMemo)
- [react-pdf Document Props](https://github.com/wojtekmaj/react-pdf#document)
- [pdf.js Worker API](https://mozilla.github.io/pdf.js/api/draft/module-pdfjsLib.html)

