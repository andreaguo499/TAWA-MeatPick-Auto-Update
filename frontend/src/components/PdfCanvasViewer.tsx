import React, { useRef, useEffect, useState } from 'react';
import { pdfjs } from 'react-pdf';
import { Spin, Button, Space } from 'antd';
import { LeftOutlined, RightOutlined } from '@ant-design/icons';

// 配置 Worker（只设置一次）
if (!pdfjs.GlobalWorkerOptions.workerSrc) {
  // 使用本地 public 文件夹中的 worker 文件
  pdfjs.GlobalWorkerOptions.workerSrc = `${process.env.PUBLIC_URL}/pdf.worker.min.mjs`;
}

interface PdfCanvasViewerProps {
  pdfData: Uint8Array;
  initialPage?: number;
  onPageChange?: (page: number) => void;
  width?: number;
}

/**
 * 原生 pdf.js Canvas 渲染器
 * 
 * 优势：
 * - 完全控制 PDF 加载和渲染流程
 * - 正确的生命周期管理（destroy）
 * - 避免 WorkerTransport 错误
 * - 使用 fetch → ArrayBuffer → getDocument({ data })
 */
const PdfCanvasViewer: React.FC<PdfCanvasViewerProps> = ({
  pdfData,
  initialPage = 1,
  onPageChange,
  width = 480,
}) => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const loadingTaskRef = useRef<pdfjs.PDFDocumentLoadingTask | null>(null);
  const pdfDocRef = useRef<pdfjs.PDFDocumentProxy | null>(null);
  
  const [currentPage, setCurrentPage] = useState(initialPage);
  const [totalPages, setTotalPages] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // 同步外部 initialPage 的变化
  useEffect(() => {
    setCurrentPage(initialPage);
  }, [initialPage]);

  useEffect(() => {
    let cancelled = false;

    async function loadPdf() {
      try {
        setLoading(true);
        setError(null);

        // 1) 使用 data 模式创建 loadingTask
        const task = pdfjs.getDocument({
          data: pdfData,
          // 配置选项，提高稳定性
          useWorkerFetch: false,
          isEvalSupported: false,
          disableFontFace: true,
        });
        loadingTaskRef.current = task;

        // 2) 等待文档准备好
        const pdf = await task.promise;
        
        if (cancelled) return;
        
        pdfDocRef.current = pdf;
        setTotalPages(pdf.numPages);
        setLoading(false);

        console.log('✅ PDF loaded successfully, pages:', pdf.numPages);
      } catch (err: any) {
        if (cancelled) return;
        
        console.error('❌ PDF load error:', err);
        setError(err.message || 'Failed to load PDF');
        setLoading(false);
      }
    }

    loadPdf();

    // 清理函数：组件卸载时正确销毁
    return () => {
      cancelled = true;
      try {
        loadingTaskRef.current?.destroy();
      } catch (e) {
        console.warn('Error destroying loading task:', e);
      }
      loadingTaskRef.current = null;
      
      try {
        pdfDocRef.current?.destroy();
      } catch (e) {
        console.warn('Error destroying PDF document:', e);
      }
      pdfDocRef.current = null;
    };
  }, [pdfData]);

  // 渲染当前页
  useEffect(() => {
    let cancelled = false;
    let renderTask: pdfjs.RenderTask | null = null;

    async function renderPage() {
      const pdf = pdfDocRef.current;
      const canvas = canvasRef.current;

      if (!pdf || !canvas || currentPage < 1 || currentPage > totalPages) {
        return;
      }

      try {
        // 3) 只在文档加载成功后才 getPage
        const page = await pdf.getPage(currentPage);
        
        if (cancelled) return;

        // 4) 渲染到 canvas
        const scale = width / page.getViewport({ scale: 1.0 }).width;
        const viewport = page.getViewport({ scale });
        
        const context = canvas.getContext('2d');
        if (!context) return;

        canvas.width = viewport.width;
        canvas.height = viewport.height;

        renderTask = page.render({
          canvasContext: context,
          viewport: viewport,
        });

        await renderTask.promise;
        
        if (cancelled) return;
        
        console.log(`✅ Page ${currentPage} rendered`);
      } catch (err: any) {
        if (cancelled) return;
        
        // 捕获渲染错误，不让它抛到控制台
        console.error('❌ Page render error:', err);
        
        // 检查是否是 Worker 已销毁的错误
        if (err.message?.includes('Worker') || err.message?.includes('destroyed')) {
          console.warn('⚠️ Render cancelled: Worker destroyed');
        }
      }
    }

    if (!loading && !error && totalPages > 0) {
      renderPage();
    }

    return () => {
      cancelled = true;
      try {
        renderTask?.cancel();
      } catch (e) {
        // Ignore cancel errors
      }
    };
  }, [currentPage, totalPages, loading, error, width]);

  const handlePageChange = (newPage: number) => {
    if (newPage < 1 || newPage > totalPages) return;
    setCurrentPage(newPage);
    onPageChange?.(newPage);
  };

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '50px' }}>
        <Spin size="large" />
        <p>Loading PDF...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div style={{ padding: '50px', color: '#ff4d4f', textAlign: 'center' }}>
        <p>Error: Unable to load PDF document</p>
        <p style={{ fontSize: '12px', color: '#666' }}>{error}</p>
      </div>
    );
  }

  return (
    <div style={{ textAlign: 'center' }}>
      <div style={{ marginBottom: '10px' }}>
        <Space>
          <Button
            icon={<LeftOutlined />}
            disabled={currentPage <= 1}
            onClick={() => handlePageChange(currentPage - 1)}
            size="small"
          >
            Previous
          </Button>
          <span>
            Page {currentPage} of {totalPages}
          </span>
          <Button
            icon={<RightOutlined />}
            disabled={currentPage >= totalPages}
            onClick={() => handlePageChange(currentPage + 1)}
            size="small"
          >
            Next
          </Button>
        </Space>
      </div>
      
      <canvas
        ref={canvasRef}
        style={{
          maxWidth: '100%',
          height: 'auto',
          boxShadow: '0 2px 8px rgba(0,0,0,0.15)',
        }}
      />
    </div>
  );
};

export default PdfCanvasViewer;

