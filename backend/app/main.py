import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import asyncio 

# Import các thành phần đã tách
from app.core.config import settings, logger
from app.db.database import init_db
from app.ai.yolo import load_yolo_model

# Import các hàm và Class MQTT
from app.mqtt.client import connect_to_mqtt, disconnect_from_mqtt, register_mqtt_handlers
from gmqtt import Client as MQTTClient 

from app.api.router import api_router 
from app.services import telegram 

# 
app = FastAPI(title="Hệ thống Nông nghiệp Thông minh")

# Cấu hình CORS 

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",  
        settings.APP_BASE_URL     
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.mount(f"/images", StaticFiles(directory=settings.UPLOAD_DIRECTORY), name="images")


app.include_router(api_router, prefix="/api")


# Xử lý STARTUP 
@app.on_event("startup")
async def on_startup():
    logger.info("--- ỨNG DỤNG FASTAPI ĐANG KHỞI ĐỘNG ---")
    
   
    init_db()
    
   
    load_yolo_model()
    
    
    logger.info("Khởi tạo MQTT Client...")
    mqtt_client = MQTTClient("fastapi-server-client-01") 
    register_mqtt_handlers(mqtt_client) 
    app.state.mqtt_client = mqtt_client 
    
    await connect_to_mqtt(mqtt_client) 
    
    
    logger.info("Khởi động Telegram Polling (chạy ngầm)...")
    asyncio.create_task(telegram.start_polling())


# Xử lý SHUTDOWN 
@app.on_event("shutdown")
async def on_shutdown():
    logger.info("--- ỨNG DỤNG FASTAPI ĐANG TẮT ---")
    
    if hasattr(app.state, 'mqtt_client'):
        await disconnect_from_mqtt(app.state.mqtt_client)


# Endpoint gốc 
@app.get("/")
def read_root():
    
    if hasattr(app.state, 'mqtt_client'):
        status = "connected" if app.state.mqtt_client.is_connected else "disconnected"
    else:
        status = "initializing"
        
    return {
        "message": "Chào mừng đến với API Nông nghiệp. Truy cập /api/docs để xem API.",
        "mqtt_status": status
    }