# PDF 加载方式重构

## 修改目的
使用 `Uint8Array` 直接传递 PDF 数据给 pdf.js，而不是通过 Blob URL，避免传递自定义 header。

## 修改内容

### 1. State 变更
```typescript
// 移除
const [pdfUrl, setPdfUrl] = useState<string | null>(null);

// 新增
const [pdfData, setPdfData] = useState<Uint8Array | null>(null);
```

### 2. PDF 数据处理函数重构
```typescript
// 旧版本: 返回 Blob
const createPdfBlob = (base64Data: string) => {
  // ... base64 解码 ...
  return new Blob([bytes], { type: 'application/pdf' });
};

// 新版本: 直接返回 Uint8Array
const createPdfData = (base64Data: string): Uint8Array | null => {
  // ... base64 解码 ...
  return bytes; // Uint8Array
};
```

### 3. 数据加载逻辑
```typescript
// 旧版本: 创建 Blob URL
const pdfBlob = createPdfBlob(result.pdf_data);
const url = URL.createObjectURL(pdfBlob);
setPdfUrl(url);

// 新版本: 直接设置 Uint8Array
const pdfBytes = createPdfData(result.pdf_data);
setPdfData(pdfBytes);
```

### 4. Document 组件调用
```typescript
// 旧版本: 传递 URL 字符串
<Document file={pdfUrl} />

// 新版本: 传递数据对象
<Document file={{ data: pdfData }} />
```

### 5. 清理逻辑简化
```typescript
// 旧版本: 需要清理 Blob URL
useEffect(() => {
  return () => {
    if (pdfUrl) {
      URL.revokeObjectURL(pdfUrl);
    }
  };
}, [pdfUrl]);

// 新版本: Uint8Array 不需要清理（已移除）
// PDF data cleanup (Uint8Array doesn't need cleanup like blob URLs)
```

## 优势

1. **无需创建 Blob URL**：避免了 URL 创建和清理的开销
2. **更直接的数据传递**：pdf.js 直接使用 `ArrayBuffer`/`Uint8Array`，无需中间转换
3. **避免潜在的 header 问题**：不通过 fetch(url) 方式加载，避免传递自定义 header
4. **内存管理更简单**：不需要手动清理 Blob URL

## 兼容性

- ✅ pdf.js 的 `getDocument()` 完全支持 `{ data: Uint8Array }` 格式
- ✅ React-PDF 的 `Document` 组件支持 `file={{ data: ArrayBuffer | Uint8Array }}` 

## 测试要点

- [ ] PDF 能正常加载显示
- [ ] 翻页功能正常
- [ ] 大文件 PDF 性能正常
- [ ] 控制台无错误或警告
- [ ] 不再出现 Blob URL 相关的错误

## 文件修改

- ✅ `frontend/src/components/TaskDetailView.tsx` - 主要修改文件
  - 移除 `pdfUrl` state
  - 新增 `pdfData` state
  - 重构 `createPdfBlob` → `createPdfData`
  - 修改 `Document` 组件的 `file` prop
  - 移除 URL 清理逻辑

