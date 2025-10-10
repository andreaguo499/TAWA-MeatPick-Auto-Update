"""
备用方案：优先使用 pdf2image(dpi=300)，失败再用 PyMuPDF
可根据需要替换 form_recognizer.py 中的 convert_pdf_to_images 方法
"""

def convert_pdf_to_images_alternative(self, pdf_path: str) -> List[Image.Image]:
    """
    Convert PDF to high-resolution images.
    Priority: pdf2image(dpi=300) > PyMuPDF(4x zoom ~288 DPI)
    """
    # 方案1: 优先使用 pdf2image (需要 Poppler)
    try:
        from pdf2image import convert_from_path
        print(f"📄 Converting PDF using pdf2image at 300 DPI...")
        images = convert_from_path(pdf_path, dpi=300)
        print(f"✅ Successfully converted {len(images)} pages using pdf2image at 300 DPI")
        return images
    except ImportError:
        print(f"⚠️ pdf2image not available, falling back to PyMuPDF")
    except Exception as e:
        print(f"⚠️ pdf2image conversion failed: {e}")
        print(f"   Falling back to PyMuPDF...")
    
    # 方案2: 回退到 PyMuPDF (不需要外部依赖)
    try:
        import fitz
        import io
        from PIL import Image
        
        doc = fitz.open(pdf_path)
        images = []
        
        if doc.page_count == 0:
            print(f"❌ PDF has no pages: {pdf_path}")
            doc.close()
            return []
        
        print(f"📄 Converting {doc.page_count} pages using PyMuPDF...")
        
        for page_num in range(doc.page_count):
            try:
                page = doc.load_page(page_num)
                # High-resolution matrix for better OCR accuracy
                # 4.0x zoom ≈ 288 DPI (close to 300 DPI standard)
                mat = fitz.Matrix(4.0, 4.0)
                pix = page.get_pixmap(matrix=mat, alpha=False)
                img_data = pix.tobytes("png")
                img = Image.open(io.BytesIO(img_data))
                images.append(img)
                print(f"✅ Page {page_num + 1} converted at ~288 DPI")
            except Exception as page_error:
                print(f"⚠️ Error converting page {page_num + 1}: {page_error}")
                continue
        
        doc.close()
        print(f"✅ Successfully converted {len(images)} pages using PyMuPDF at ~288 DPI")
        return images
        
    except Exception as e2:
        print(f"❌ Both conversion methods failed:")
        print(f"   pdf2image error: {e if 'e' in locals() else 'Not attempted'}")
        print(f"   PyMuPDF error: {e2}")
        return []


# DPI 对照表
"""
PyMuPDF 缩放倍数 vs DPI 对照:
- Matrix(1.0, 1.0) ≈  72 DPI (默认，不清晰)
- Matrix(2.0, 2.0) ≈ 144 DPI (较清晰)
- Matrix(3.0, 3.0) ≈ 216 DPI (清晰)
- Matrix(4.0, 4.0) ≈ 288 DPI (高清，推荐)
- Matrix(5.0, 5.0) ≈ 360 DPI (超清，文件大)

pdf2image DPI 设置:
- dpi=150: 低质量，快速
- dpi=200: 中等质量
- dpi=300: 高质量，OCR推荐 ✅
- dpi=600: 超高质量，文件很大
"""

