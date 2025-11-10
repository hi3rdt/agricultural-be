from fastapi import APIRouter, HTTPException, Request 
from fastapi.concurrency import run_in_threadpool
from app.db.models import ControlRequest
from app.db import crud
from app.core.config import settings, logger
import json

router = APIRouter()

@router.get("/data")
async def get_data(limit: int = 100, offset: int = 0):
    """
    API cho Next.js lấy dữ liệu lịch sử để vẽ biểu đồ.
    Logic cũ (từ /data)
    """
    # Dùng run_in_threadpool vì crud.get_paginated_data dùng sqlite (blocking)
    data = await run_in_threadpool(crud.get_paginated_data, limit, offset)
    return data

@router.get("/latest")
async def get_latest_data():
    """
    API cho Next.js lấy dữ liệu mới nhất.
    Logic cũ (từ /latest, đã sửa để lấy bản ghi CẢM BIẾN mới nhất)
    """
    data = await run_in_threadpool(crud.get_latest_sensor_data)
    return data

@router.post("/control")
async def update_control(control_req: ControlRequest, http_request: Request): # <-- Thêm http_request
    """
    API cho Next.js gửi lệnh điều khiển.
    Logic cũ (từ /control) NHƯNG ĐÃ THÊM MQTT PUBLISH
    """
    logger.info(f"Nhận yêu cầu điều khiển từ Next.js: {control_req.dict()}")
    
    # Validation (Logic của bạn, không đổi)
    if control_req.low_threshold >= control_req.high_threshold:
        logger.warning(f"Cảnh báo: Low threshold ({control_req.low_threshold}) >= High threshold ({control_req.high_threshold})")
    
    # Lưu lệnh vào CSDL (Logic cũ)
    await run_in_threadpool(crud.save_control_request, control_req)
    
    #  GỬI LỆNH QUA MQTT (LOGIC MỚI)
    try:
        control_payload = control_req.dict()
        json_payload = json.dumps(control_payload)
        
        # LẤY CLIENT TỪ APP.STATE 
        mqtt_client = http_request.app.state.mqtt_client
        
        logger.info(f"Đang publish lệnh tới topic '{settings.MQTT_CONTROL_TOPIC}'")
        
        # Publish lệnh
        mqtt_client.publish(settings.MQTT_CONTROL_TOPIC, json_payload, qos=1) 

        return {"message": "Đã gửi lệnh điều khiển thành công", "config": control_req.dict()}
        
    except Exception as e:
        logger.error(f"Lỗi khi publish MQTT: {e}")
        raise HTTPException(status_code=500, detail="Lỗi server khi gửi lệnh MQTT")