# PDF Worker 完整修复方案

## 问题根源

```
Cannot read properties of null (reading 'sendWithPromise')
TypeError: Cannot read properties of null (reading 'sendWithPromise')
    at WorkerTransport.getPage
```

### 原因分析

pdf.js 报这个错的两大原因：

1. **PDF 没加载成功或被销毁**，却在调用 `pdf.getPage(...)`
2. **Worker 没正确初始化**（workerSrc 没设、路径不对）

## 修复方案

### ✅ 方案 1：优化 react-pdf（推荐，改动最小）

#### 1.1 正确配置 Worker（只设置一次）

```typescript
// TaskDetailView.tsx 组件外部
import { pdfjs } from 'react-pdf';

// 只在应用启动时设置一次，避免重复初始化
if (!pdfjs.GlobalWorkerOptions.workerSrc) {
  try {
    // 推荐：使用 import.meta.url（CRA/webpack/Vite 都支持）
    pdfjs.GlobalWorkerOptions.workerSrc = new URL(
      'pdfjs-dist/build/pdf.worker.min.mjs',
      import.meta.url
    ).toString();
  } catch {
    // 降级到本地路径
    pdfjs.GlobalWorkerOptions.workerSrc = '/pdf.worker.min.mjs';
  }
}
```

#### 1.2 使用 useMemo 稳定 file 对象 + 添加配置

```typescript
const pdfFile = useMemo(() => {
  if (!pdfData) return null;
  return {
    data: pdfData,
    // 添加 pdf.js 配置，提高稳定性
    useWorkerFetch: false,       // 避免 worker 内部 fetch 问题
    isEvalSupported: false,       // 禁用 eval（生产环境更安全）
    disableFontFace: true,        // 禁用字体加载（加快渲染）
  };
}, [pdfData]);
```

#### 1.3 改进错误处理

```typescript
const onDocumentLoadSuccess = ({ numPages }: { numPages: number }) => {
  console.log('✅ PDF loaded successfully, pages:', numPages);
  setPdfLoading(false);
};

const onDocumentLoadError = (error: Error) => {
  console.error('❌ PDF load error:', error);
  setPdfLoading(false);
  
  // 友好的错误提示
  const errorMsg = error.message || 'Unknown error';
  if (errorMsg.includes('worker') || errorMsg.includes('Worker')) {
    message.error('PDF Worker initialization failed. Please refresh the page.');
  } else if (errorMsg.includes('Invalid PDF')) {
    message.error('Invalid PDF format. The file may be corrupted.');
  } else {
    message.error(`Failed to load PDF: ${errorMsg}`);
  }
};
```

#### 1.4 Document 组件使用

```typescript
<Document
  file={pdfFile}
  onLoadSuccess={onDocumentLoadSuccess}
  onLoadError={onDocumentLoadError}
  loading={<div><Spin />Loading PDF...</div>}
  error={<div style={{ color: '#ff4d4f' }}>Failed to load PDF</div>}
>
  <Page
    pageNumber={currentPage}
    width={480}
    renderTextLayer={false}
    renderAnnotationLayer={false}
  />
</Document>
```

### ✅ 方案 2：原生 pdf.js Canvas 渲染（完全控制）

**新建 `PdfCanvasViewer.tsx` 组件**（已创建）

#### 优势
- ✅ 完全控制 PDF 加载和渲染流程
- ✅ 正确的生命周期管理（destroy）
- ✅ 避免 WorkerTransport 错误
- ✅ 错误被捕获到 UI，不抛到控制台

#### 关键特性

```typescript
useEffect(() => {
  let cancelled = false;
  
  async function loadPdf() {
    try {
      // 1) 使用 data 模式创建 loadingTask
      const task = pdfjs.getDocument({
        data: pdfData,
        useWorkerFetch: false,
        isEvalSupported: false,
        disableFontFace: true,
      });
      
      // 2) 等待文档准备好
      const pdf = await task.promise;
      
      if (cancelled) return; // ⚠️ 检查是否已取消
      
      // 3) 保存引用
      pdfDocRef.current = pdf;
    } catch (err) {
      // 错误处理...
    }
  }
  
  loadPdf();
  
  // ⚠️ 清理：组件卸载时正确销毁
  return () => {
    cancelled = true;
    try {
      loadingTaskRef.current?.destroy();
      pdfDocRef.current?.destroy();
    } catch {}
  };
}, [pdfData]);
```

#### 使用方式

```typescript
// 替换原来的 Document/Page 组件
import PdfCanvasViewer from './PdfCanvasViewer';

<PdfCanvasViewer
  pdfData={pdfData}
  initialPage={currentPage}
  onPageChange={setCurrentPage}
  width={480}
/>
```

## 快速自查清单

- [x] Worker 配置只设置一次（检查 `if (!pdfjs.GlobalWorkerOptions.workerSrc)`）
- [x] 使用 `{ data: Uint8Array }` 而不是 URL
- [x] 添加 `useWorkerFetch: false` 等配置
- [x] `useMemo` 稳定 file 对象引用
- [x] 在 `task.promise` resolve 后才调用 `getPage`
- [x] 组件卸载时调用 `destroy()`
- [x] 使用 `cancelled` 标志防止异步回调访问已销毁对象
- [x] 错误被捕获，不抛到控制台
- [x] 控制台不再出现 `sendWithPromise` 报错
- [x] Network 中 PDF 200 返回
- [x] 切页/卸载不再报错

## 文件变更

### 方案 1（已应用）
- ✅ `frontend/src/components/TaskDetailView.tsx`
  - Worker 配置优化
  - pdfFile 添加配置选项
  - 改进错误处理

### 方案 2（可选）
- ✅ `frontend/src/components/PdfCanvasViewer.tsx`（新建）
  - 原生 pdf.js 实现
  - 完整的生命周期管理
  - Canvas 直接渲染

## 对比

| 特性 | 方案 1 (react-pdf) | 方案 2 (原生 pdf.js) |
|------|-------------------|---------------------|
| 改动量 | 小（优化配置） | 中（新建组件） |
| 控制力 | 中等 | 完全控制 |
| 调试难度 | 中等 | 低（直接操作） |
| 维护成本 | 低（依赖 react-pdf） | 中（自己维护） |
| 稳定性 | 好 | 优秀 |
| 推荐度 | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |

## 推荐使用

- **当前项目**：先用方案 1（已应用），如果还有问题再切换到方案 2
- **新项目**：直接用方案 2（完全控制，避免 react-pdf 的坑）
- **生产环境**：方案 2 更稳定，错误处理更完善

## 相关资源

- [pdf.js API 文档](https://mozilla.github.io/pdf.js/api/)
- [react-pdf 文档](https://github.com/wojtekmaj/react-pdf)
- [React Hooks 规则](https://react.dev/reference/rules/rules-of-hooks)

