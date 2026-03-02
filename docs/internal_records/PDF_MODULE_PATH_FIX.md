# PDF 模块路径修复

## 问题
```
Module not found: Error: Can't resolve 'pdfjs-dist/build/pdf.worker.min.mjs'
Cannot find module 'pdfjs-dist' or its corresponding type declarations.
```

## 原因

项目使用的是 `react-pdf`，它已经包含了 `pdfjs-dist`。直接导入 `pdfjs-dist` 会导致：
1. 模块找不到（如果没有单独安装 `pdfjs-dist`）
2. 版本冲突（`react-pdf` 和单独安装的 `pdfjs-dist` 版本可能不匹配）
3. Worker 路径错误

## 解决方案

### ✅ 从 react-pdf 导入 pdfjs

```typescript
// ❌ 错误：直接导入 pdfjs-dist
import * as pdfjs from 'pdfjs-dist';

// ✅ 正确：从 react-pdf 导入
import { pdfjs } from 'react-pdf';
```

### ✅ 使用本地 Worker 文件

```typescript
// ❌ 错误：尝试使用 import.meta.url 或 npm 包路径
pdfjs.GlobalWorkerOptions.workerSrc = new URL(
  'pdfjs-dist/build/pdf.worker.min.mjs',
  import.meta.url
).toString();

// ✅ 正确：使用 public 文件夹中的 worker
pdfjs.GlobalWorkerOptions.workerSrc = `${process.env.PUBLIC_URL}/pdf.worker.min.mjs`;
```

## 完整配置

### TaskDetailView.tsx
```typescript
import { pdfjs } from 'react-pdf';

// 设置 Worker（只设置一次）
if (!pdfjs.GlobalWorkerOptions.workerSrc) {
  pdfjs.GlobalWorkerOptions.workerSrc = `${process.env.PUBLIC_URL}/pdf.worker.min.mjs`;
}
```

### PdfCanvasViewer.tsx
```typescript
import { pdfjs } from 'react-pdf';

// 配置 Worker（只设置一次）
if (!pdfjs.GlobalWorkerOptions.workerSrc) {
  pdfjs.GlobalWorkerOptions.workerSrc = `${process.env.PUBLIC_URL}/pdf.worker.min.mjs`;
}
```

## 文件结构

确保 Worker 文件在正确位置：

```
frontend/
├── public/
│   ├── pdf.worker.min.mjs  ✅ Worker 文件
│   ├── index.html
│   └── ...
└── src/
    └── components/
        └── TaskDetailView.tsx
```

## 为什么这样做

### 1. 避免重复依赖
`react-pdf` 已经依赖了 `pdfjs-dist`，无需再次安装：

```json
// package.json
{
  "dependencies": {
    "react-pdf": "^7.x.x"  // 已包含 pdfjs-dist
  }
}
```

### 2. 版本一致性
从 `react-pdf` 导入确保使用的是兼容的 pdf.js 版本。

### 3. 简单的路径管理
使用 `process.env.PUBLIC_URL` 自动处理开发/生产环境的路径差异：

- 开发环境：`http://localhost:3000/pdf.worker.min.mjs`
- 生产环境：`https://yourdomain.com/pdf.worker.min.mjs`

## 快速验证

### 1. 检查 Worker 文件存在
```bash
ls frontend/public/pdf.worker.min.mjs
```

### 2. 检查控制台
启动应用后，不应该看到：
- ❌ "Module not found" 错误
- ❌ "Cannot find module 'pdfjs-dist'" 错误
- ❌ Worker 加载失败错误

### 3. 检查 Network
打开 Network 面板，应该看到：
- ✅ `pdf.worker.min.mjs` 加载成功 (200)

## 常见问题

### Q: 如果 Worker 文件不存在怎么办？

A: 从 `node_modules` 复制：

```bash
# 在 frontend 目录下执行
cp node_modules/pdfjs-dist/build/pdf.worker.min.mjs public/
```

或者从 react-pdf 复制：
```bash
cp node_modules/react-pdf/dist/esm/pdf.worker.min.mjs public/
```

### Q: 可以使用 CDN 吗？

A: 可以，但不推荐（版本可能不匹配）：

```typescript
pdfjs.GlobalWorkerOptions.workerSrc = 
  'https://unpkg.com/pdfjs-dist@3.11.174/build/pdf.worker.min.js';
```

### Q: import.meta.url 为什么不工作？

A: 因为：
1. CRA 的 webpack 配置可能不支持对 `node_modules` 使用 `import.meta.url`
2. 即使支持，路径解析也可能出错
3. 使用 `PUBLIC_URL` 更简单、更可靠

## 文件变更

- ✅ `frontend/src/components/TaskDetailView.tsx`
  - 从 `react-pdf` 导入 `pdfjs`
  - 使用 `PUBLIC_URL` 路径

- ✅ `frontend/src/components/PdfCanvasViewer.tsx`
  - 从 `react-pdf` 导入 `pdfjs`
  - 使用 `PUBLIC_URL` 路径

- ✅ `frontend/public/pdf.worker.min.mjs`
  - Worker 文件已存在 ✓

## 测试清单

- [x] 编译通过，无 "Module not found" 错误
- [x] 运行时无 Worker 相关错误
- [x] PDF 能正常加载和显示
- [x] Network 中 Worker 文件加载成功 (200)
- [x] 控制台无 TypeScript 错误

现在应该可以正常编译和运行了！🎉

