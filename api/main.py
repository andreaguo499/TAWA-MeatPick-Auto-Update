import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from typing import Dict, Any
from pathlib import Path
from dotenv import load_dotenv
from loguru import logger
from api.task_review_handler import TaskReviewAPIFactory, APIMode

# 创建FastAPI应用
app = FastAPI(title="Task Review API", version="1.0.0")

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # React开发服务器
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
load_dotenv()
# 获取API模式
API_MODE = os.getenv("API_MODE", "mock").lower()
api_handler = TaskReviewAPIFactory.create_handler(APIMode(API_MODE))

def _safe_serialize(obj):
    """
    防止 ObjectId / datetime / 自定义模型 直接塞进 JSON 报错。
    你用 Mongo 就把 _id 转成 str；用 Pydantic v2 就 model.model_dump()。
    """
    try:
        # 如果是 Pydantic 模型
        if hasattr(obj, "model_dump"):
            d = obj.model_dump()
        elif hasattr(obj, "dict"):
            d = obj.dict()
        elif isinstance(obj, dict):
            d = dict(obj)
        else:
            d = obj.__dict__
        # 处理常见不可序列化字段
        if "_id" in d:
            d["_id"] = str(d["_id"])
        # 其他需要转字符串的类型也在这里处理
        return d
    except Exception:
        return {"raw": str(obj)}

@app.get("/")
async def root():
    return {"message": "Task Review API is running", "mode": API_MODE}

@app.get("/api/tasks/human-review")
async def get_human_review_tasks():
    """获取需要人工审核的任务列表"""
    try:
        tasks = await api_handler.get_human_review_tasks()
        return {"tasks": [_safe_serialize(t) for t in tasks]}
    except Exception as e:
        logger.exception("GET /api/tasks/human-review failed")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/tasks/reviewed")
async def get_reviewed_tasks():
    """获取已审核完成的任务列表"""
    try:
        tasks = await api_handler.get_reviewed_tasks()
        return {"tasks": [_safe_serialize(t) for t in tasks]}
    except Exception as e:
        logger.exception("GET /api/tasks/reviewed failed")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/tasks/drafts")
async def get_draft_tasks():
    """获取所有有草稿的任务列表"""
    try:
        tasks = await api_handler.get_draft_tasks()
        # 确保可序列化
        return {"tasks": [_safe_serialize(t) for t in tasks]}
    except Exception as e:
        logger.exception("GET /api/tasks/drafts failed")
        # 临时把错误写进 detail，方便你在前端/PowerShell 里直接看到
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/tasks/{task_id}")
async def get_task_detail(task_id: str):
    """获取特定任务的详细信息"""
    try:
        task = await api_handler.get_task_detail(task_id)
        if task is None:
            raise HTTPException(status_code=404, detail="Task not found")
        return task
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/tasks/{task_id}/review")
async def submit_review(task_id: str, submission: Dict[str, Any]):
    """提交审核结果"""
    try:
        # 确保task_id匹配
        submission["task_id"] = task_id
        result = await api_handler.submit_review(submission)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/tasks/{task_id}/draft")
async def save_draft(task_id: str, draft: Dict[str, Any]):
    """保存审核草稿"""
    try:
        # 确保task_id匹配
        draft["task_id"] = task_id
        result = await api_handler.save_draft(draft)
        return result
    except Exception as e:
        logger.exception(f"PUT /api/tasks/{task_id}/draft failed")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/files/{task_id}/preview")
async def get_file_preview(task_id: str):
    """获取文件预览"""
    try:
        if API_MODE == "mock":
            # 返回一个示例PDF文件
            return {"message": "Mock file preview", "task_id": task_id}
        else:
            # 实际实现中，这里应该根据task_id查找文件路径并返回文件
            raise HTTPException(status_code=501, detail="File preview not implemented for database mode")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/images/{pdf_name}/{image_prefix}")
async def get_cropped_image(pdf_name: str, image_prefix: str):
    """获取裁剪后的图片，自动获取最新版本"""
    try:
        # Get absolute path to ensure we're looking in the right place
        import os
        current_dir = Path(os.getcwd())
        gemini_output_dir = current_dir / "gemini_output"
        pdf_folder = gemini_output_dir / pdf_name

        print(f"🔍 Looking for image:")
        print(f"   Current dir: {current_dir}")
        print(f"   PDF name: {pdf_name}")
        print(f"   Image prefix: {image_prefix}")
        print(f"   Looking in: {pdf_folder}")
        print(f"   Folder exists: {pdf_folder.exists()}")

        if not pdf_folder.exists():
            # Try to list what folders DO exist
            if gemini_output_dir.exists():
                existing_folders = [f.name for f in gemini_output_dir.iterdir() if f.is_dir()]
                print(f"   Available folders in gemini_output: {existing_folders}")
                raise HTTPException(
                    status_code=404, 
                    detail=f"PDF folder not found: {pdf_name}. Available folders: {existing_folders}"
                )
            else:
                raise HTTPException(
                    status_code=404, 
                    detail=f"gemini_output directory not found at: {gemini_output_dir}"
                )

        # 查找匹配的图片文件（可能有多个版本，带时间戳）
        # 格式: picked_crop_[pdf file name]_page#_row#_[timestamp].png
        matching_files = list(pdf_folder.glob(f"{image_prefix}_*.png"))

        print(f"   Pattern: {image_prefix}_*.png")
        print(f"   Matching files: {[f.name for f in matching_files]}")

        if not matching_files:
            # List all PNG files in the folder to help debug
            all_pngs = list(pdf_folder.glob("*.png"))
            print(f"   All PNG files in folder: {[f.name for f in all_pngs]}")
            raise HTTPException(
                status_code=404, 
                detail=f"Image not found: {image_prefix}. Available images: {[f.name for f in all_pngs[:5]]}"
            )

        # 按修改时间排序，获取最新的文件
        latest_file = max(matching_files, key=lambda p: p.stat().st_mtime)
        print(f"   ✅ Serving file: {latest_file.name}")

        return FileResponse(
            path=str(latest_file),
            media_type="image/png",
            headers={
                "Cache-Control": "no-cache",
                "Access-Control-Allow-Origin": "*"
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        print(f"   ❌ Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000) 