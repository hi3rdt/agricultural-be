# app/api/endpoints/camera.py

from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from app.core.config import settings, logger
from app.db.database import capture_state 
from app.db import crud # Import crud để thao tác file
from app.ai import yolo
import os
import time

router = APIRouter()

@router.post("/upload-image-raw/")
async def upload_image_raw(request: Request):
    """
    API (HTTP POST) để ESP32-CAM gửi ảnh lên.
    Logic cũ (từ /upload-image-raw)
    """
    try:
        image_bytes = await request.body()
        if not image_bytes:
            raise HTTPException(status_code=400, detail="Không có ảnh nào được gửi.")

        filename = f"plant_{int(time.time())}.jpg"
        file_path = os.path.join(settings.UPLOAD_DIRECTORY, filename)
        
        with open(file_path, "wb") as f:
            f.write(image_bytes)
        logger.info(f"Đã lưu ảnh: {file_path}")

        # Chạy AI và tự động gửi thông báo Telegram
        await yolo.predict_and_notify(file_path)
        
        return {"status": "success", "filename": filename}
    
    except Exception as e:
        logger.error(f"Lỗi nghiêm trọng khi upload ảnh: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Lỗi server: {str(e)}")


@router.post("/capture-request")
async def request_capture():
    """
    API cho Next.js yêu cầu chụp ảnh.
    Logic cũ (từ /api/capture-request)
    """
    global capture_state
    capture_state["capture_requested"] = True
    logger.info(" Nhận được yêu cầu chụp ảnh từ Dashboard ")
    return {"message": "Đã gửi yêu cầu chụp"}


@router.get("/cam-command")
async def get_cam_command():
    """
    API cho ESP32-CAM gọi (HTTP Polling).
    Logic cũ (từ /cam-command)
    """
    global capture_state
    if capture_state["capture_requested"]:
        capture_state["capture_requested"] = False
        logger.info(">>> Gửi lệnh 'capture' đến ESP32-CAM <<<")
        return {"command": "capture"}
    else:
        return {"command": "wait"}

#  API THƯ VIỆN ẢNH 

@router.get("/images")
async def get_image_gallery():
    """
    API cho Next.js lấy danh sách ảnh đã chụp.
    """
    images_list = await run_in_threadpool(crud.get_image_gallery)
    return images_list

@router.delete("/images/{filename}")
async def delete_image(filename: str):
    """
    API cho Next.js xóa 1 ảnh.
    """
    status_code, message = await run_in_threadpool(crud.delete_image_file, filename)
    if status_code != 200:
        raise HTTPException(status_code=status_code, detail=message)
    return {"message": message, "filename": filename}