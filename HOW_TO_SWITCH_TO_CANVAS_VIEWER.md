# 如何切换到 Canvas 渲染器

如果 react-pdf 还有问题，可以快速切换到原生 pdf.js Canvas 渲染器。

## 步骤 1：在 TaskDetailView.tsx 顶部导入

```typescript
// 添加这一行
import PdfCanvasViewer from './PdfCanvasViewer';
```

## 步骤 2：替换 PDF 渲染部分

找到这段代码（约在第 650 行）：

```typescript
{!pdfFile ? (
  <div style={{ padding: '50px', color: '#ff4d4f' }}>
    <p>Error: Unable to load PDF document</p>
  </div>
) : (
  <>
    <Document
      file={pdfFile}
      onLoadSuccess={onDocumentLoadSuccess}
      onLoadError={onDocumentLoadError}
      // ... 更多配置
    >
      <Page
        pageNumber={currentPage}
        width={480}
        // ...
      />
    </Document>
    
    <div style={{ marginTop: '10px' }}>
      <Pagination ... />
    </div>
  </>
)}
```

替换为：

```typescript
{!pdfData ? (
  <div style={{ padding: '50px', color: '#ff4d4f' }}>
    <p>Error: Unable to load PDF document</p>
  </div>
) : (
  <PdfCanvasViewer
    pdfData={pdfData}
    initialPage={currentPage}
    onPageChange={setCurrentPage}
    width={480}
  />
)}
```

## 步骤 3：移除不需要的代码

### 3.1 移除 react-pdf 导入（可选）

```typescript
// 可以注释掉这一行
// import { Document, Page, pdfjs } from 'react-pdf';
```

### 3.2 移除 pdfFile useMemo（可选）

```typescript
// 不再需要 pdfFile，可以注释掉
// const pdfFile = useMemo(() => { ... }, [pdfData]);
```

### 3.3 移除回调函数（可选）

```typescript
// 不再需要这两个回调
// const onDocumentLoadSuccess = ...
// const onDocumentLoadError = ...
```

## 完整示例

```typescript
import PdfCanvasViewer from './PdfCanvasViewer';

// ... 组件内部 ...

<Card title="PDF Preview" style={{ height: '700px' }}>
  <div style={{ height: '600px', overflow: 'auto' }}>
    {!pdfData ? (
      <div style={{ padding: '50px', color: '#ff4d4f' }}>
        <p>Error: Unable to load PDF document</p>
      </div>
    ) : (
      <PdfCanvasViewer
        pdfData={pdfData}
        initialPage={currentPage}
        onPageChange={setCurrentPage}
        width={480}
      />
    )}
  </div>
</Card>
```

## 对比

### 方案 1（当前）：react-pdf
```typescript
<Document file={pdfFile}>
  <Page pageNumber={currentPage} width={480} />
</Document>
```

### 方案 2（Canvas）：原生 pdf.js
```typescript
<PdfCanvasViewer
  pdfData={pdfData}
  initialPage={currentPage}
  onPageChange={setCurrentPage}
  width={480}
/>
```

## 优势

- ✅ **完全控制**：直接操作 pdf.js API
- ✅ **错误处理**：所有错误被捕获到 UI，不抛到控制台
- ✅ **生命周期**：正确的 destroy() 调用
- ✅ **性能**：直接 Canvas 渲染，无中间层
- ✅ **稳定性**：避免 WorkerTransport 错误

## 何时切换

**建议先使用方案 1（已应用）**，如果遇到：

- ❌ Worker 错误持续出现
- ❌ PDF 加载不稳定
- ❌ 需要更精细的控制
- ❌ 需要自定义渲染逻辑

则切换到方案 2。

## 回滚

如果想切回 react-pdf，只需：

1. 恢复 `Document` 和 `Page` 组件
2. 恢复 `pdfFile` useMemo
3. 移除 `PdfCanvasViewer` 导入

就这么简单！🎉

