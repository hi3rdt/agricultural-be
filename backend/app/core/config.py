from pydantic_settings import BaseSettings
import os
import logging

class Settings(BaseSettings):
    
    TELEGRAM_BOT_TOKEN: str
    TELEGRAM_CHAT_ID: str
    OPENWEATHER_API_KEY: str
    GEMINI_API_KEY: str
    MQTT_BROKER_HOST: str
    MQTT_BROKER_PORT: int
    MQTT_USERNAME: str
    MQTT_PASSWORD: str
    MQTT_SENSOR_TOPIC: str
    MQTT_CONTROL_TOPIC: str
    DB_FILE: str
    YOLO_MODEL_PATH: str
    UPLOAD_DIRECTORY: str
    APP_BASE_URL: str

    class Config:
        env_file = ".env"
        env_file_encoding = 'utf-8'


settings = Settings()


# Cấu hình logging
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("fastapi.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Tạo thư mục Upload
if not os.path.exists(settings.UPLOAD_DIRECTORY):
    os.makedirs(settings.UPLOAD_DIRECTORY)
    logger.info(f"Đã tạo thư mục lưu ảnh: {settings.UPLOAD_DIRECTORY}")