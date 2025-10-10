import os
import io
import json
import google.generativeai as genai
from dotenv import load_dotenv
import fitz  # PyMuPDF
from pathlib import Path
import time

# 加载环境变量 (包括你的 Gemini API 密钥)
load_dotenv()
API_KEY = os.getenv("GOOGLE_API_KEY")

if not API_KEY:
    raise ValueError("未找到 GOOGLE_API_KEY。请在 .env 文件中设置。")

genai.configure(api_key=API_KEY)

# --- Gemini 提取指令 (保持不变) ---
gemini_instruction = """
请从图片中提取以下信息，并严格按照给定的 JSON 格式输出。
- "TO": 对应 "Transfer Order" 右侧的数字。
- "OB": 对应 "O/B Delivery" 右侧的数字。
- "Items": 一个数组，包含每个项目的信息。
  - "Item": 对应 "Item Number" 下方的值。
  - "Qty Order": 对应 Qty Order 下方的值
  - "UOM": 对应 "UOM" 下方的值。
  - "Picked": 当UOM 为LB 的时候对应 "Qty Picked" 下方的值。请注意，这个值被`[`和`]`包裹起来，不要将括号识别为数字。这个值可能包含小数点，请保留所有数字。当UOM不是LB的时候，通常会手写一个数字在[]的右边，通常以一根斜线开始，可能只有斜线而没有数字，意味着数量为0

如果某个值在图片中找不到，请设置为 null。请确保输出是有效的 JSON 字符串，不要包含任何额外的文本或说明。
"""

# --- 辅助函数：将PDF单页提取为独立的PDF字节流 ---
def get_pdf_page_bytes(original_pdf_doc: fitz.Document, page_index: int) -> bytes | None:
    """
    从原始PDF文档中提取指定页码，并将其作为独立的PDF字节流返回。
    """
    try:
        # 创建一个新的空白文档
        single_page_doc = fitz.open()
        
        # 从原始文档中插入指定页
        # 注意：insert_pdf(src_doc, from_page, to_page) 
        # from_page 和 to_page 都是0-indexed
        single_page_doc.insert_pdf(original_pdf_doc, from_page=page_index, to_page=page_index)
        
        # 将新文档保存到内存中的字节流
        pdf_bytes = single_page_doc.tobytes()
        single_page_doc.close() # 关闭临时文档
        return pdf_bytes
    except Exception as e:
        print(f"提取PDF页 {page_index} 到单页PDF字节流时发生错误: {e}")
        return None

def call_gemini_api(pdf_bytes: bytes, instruction: str) -> dict | None:
    """
    调用 Gemini API，以PDF字节流形式传递内容，并尝试解析其 JSON 响应。
    """
    model = genai.GenerativeModel('gemini-1.5-flash')

    try:
        contents = [
            instruction,
            {
                'mime_type': 'application/pdf',
                'data': pdf_bytes
            }
        ]

        response = model.generate_content(contents)
        
        # 尝试从响应中提取 JSON 字符串
        response_text = response.text.strip()
        
        # 尝试去除可能的 markdown 格式（例如 ```json ... ```）
        if response_text.startswith("```json") and response_text.endswith("```"):
            response_text = response_text[len("```json"): -len("```")].strip()
        elif response_text.startswith("```") and response_text.endswith("```"):
            response_text = response_text[len("```"): -len("```")].strip()
            
        return json.loads(response_text)
    except Exception as e:
        print(f"调用 Gemini API 或解析响应时发生错误: {e}")
        print(f"原始 Gemini 响应（如果存在）: {response.text if 'response' in locals() else 'N/A'}")
        return None

# --- 主处理函数 (大部分逻辑不变，仅调整内部API调用) ---
def process_pdf_folder_with_gemini(input_folder: Path, output_folder: Path):
    """
    遍历指定文件夹中的所有PDF文件，按页提取为单页PDF，调用Gemini API，
    将结果保存为JSON文件。
    """
    if not input_folder.is_dir():
        print(f"错误: 输入文件夹 '{input_folder}' 不存在或不是一个目录。")
        return

    output_folder.mkdir(parents=True, exist_ok=True) # 创建输出文件夹

    pdf_files = sorted(list(input_folder.glob("*.pdf")))
    if not pdf_files:
        print(f"在 '{input_folder}' 中未找到任何 PDF 文件。")
        return

    print(f"找到 {len(pdf_files)} 个 PDF 文件进行处理。")

    for pdf_file_path in pdf_files:
        print(f"\n--- 正在处理 PDF 文件: {pdf_file_path.name} ---")
        
        all_pages_data = [] # 存储当前PDF所有页面的提取数据

        original_pdf_doc = None 
        try:
            original_pdf_doc = fitz.open(pdf_file_path)
            total_pages = original_pdf_doc.page_count
            print(f"PDF '{pdf_file_path.name}' 总页数: {total_pages}")

            for page_index in range(total_pages):
                print(f"  - 正在处理第 {page_index + 1}/{total_pages} 页...")
                
                # 获取单页PDF的字节流
                pdf_page_bytes = get_pdf_page_bytes(original_pdf_doc, page_index)
                
                if pdf_page_bytes:
                    gemini_result = call_gemini_api(pdf_page_bytes, gemini_instruction)
                    if gemini_result:
                        # 为每页结果添加页码信息
                        gemini_result['page_number'] = page_index
                        all_pages_data.append(gemini_result)
                        print(f"    √ 第 {page_index + 1} 页提取成功。")
                    else:
                        print(f"    X 第 {page_index + 1} 页 Gemini 提取失败或返回无效JSON。")
                        all_pages_data.append({"page_number": page_index, "error": "Gemini extraction failed or invalid JSON"})
                else:
                    print(f"    X 无法从 PDF 提取第 {page_index + 1} 页字节流。")
                    all_pages_data.append({"page_number": page_index, "error": "Failed to extract page as PDF bytes"})
                
                # 适当的延迟以避免API速率限制 (根据你的API配额调整)
                time.sleep(1) # 每页之间暂停1秒

        except fitz.FileNotFoundError:
            print(f"错误: PDF 文件 '{pdf_file_path.name}' 未找到。跳过。")
            continue
        except Exception as e:
            print(f"处理 PDF 文件 '{pdf_file_path.name}' 时发生未知错误: {e}")
            all_pages_data.append({"error": f"Overall PDF processing failed: {e}"})
        finally:
            if original_pdf_doc:
                original_pdf_doc.close() # 确保关闭原始 PDF 文档

        # 将当前 PDF 的所有页面数据写入 JSON 文件
        output_json_filename = pdf_file_path.stem + ".json" # 使用 .stem 获取不带扩展名的文件名
        output_json_path = output_folder / output_json_filename

        try:
            with open(output_json_path, 'w', encoding='utf-8') as f:
                json.dump(all_pages_data, f, indent=2, ensure_ascii=False)
            print(f"√ 已将 '{pdf_file_path.name}' 的所有页面数据保存到 '{output_json_path.name}'")
        except Exception as e:
            print(f"错误: 写入 JSON 文件 '{output_json_path.name}' 失败: {e}")

# --- 主程序入口 ---
if __name__ == "__main__":
    # --- 配置输入和输出文件夹路径 ---
    # 假设 'input_pdfs' 文件夹在脚本的同级目录
    input_folder_path = Path("input_pdfs") 
    output_folder_path = Path("gemini_output")

    # 创建示例输入文件夹和PDF文件用于测试 (如果不存在)
    input_folder_path.mkdir(parents=True, exist_ok=True)
    if not any(input_folder_path.iterdir()): # 如果文件夹为空，则创建一些示例PDF
        print(f"输入文件夹 '{input_folder_path}' 为空，正在创建示例 PDF 文件...")
        try:
            # 创建 PDF1.pdf (3页)
            doc1 = fitz.open()
            for i in range(3):
                page = doc1.new_page()
                page.insert_text(fitz.Point(50, 50), f"PDF1 - Page {i+1}. Transfer Order: 12345. O/B Delivery: 67890.\nItem Number: ITEM_A\nQty Order: 10\nUOM: EA\nPicked: [5]")
            doc1.save(input_folder_path / "PDF1.pdf")
            doc1.close()
            print("  - 'PDF1.pdf' 已生成。")

            # 创建 PDF2.pdf (2页)
            doc2 = fitz.open()
            for i in range(2):
                page = doc2.new_page()
                page.insert_text(fitz.Point(50, 50), f"PDF2 - Page {i+1}. Transfer Order: 98765. O/B Delivery: 43210.\nItem Number: ITEM_B\nQty Order: 20\nUOM: LB\nPicked: [15.5]")
                page.insert_text(fitz.Point(50, 100), f"Item Number: ITEM_C\nQty Order: 5\nUOM: CS\nPicked: /2") # 模拟UOM不是LB的情况
            doc2.save(input_folder_path / "PDF2.pdf")
            doc2.close()
            print("  - 'PDF2.pdf' 已生成。")

        except Exception as e:
            print(f"无法生成测试 PDF 文件: {e}. 请手动准备 PDF 文件到 '{input_folder_path}'。")

    print(f"开始处理 '{input_folder_path}' 中的 PDF 文件，输出到 '{output_folder_path}'...")
    process_pdf_folder_with_gemini(input_folder_path, output_folder_path)
    print("\n所有 PDF 文件处理完毕。")