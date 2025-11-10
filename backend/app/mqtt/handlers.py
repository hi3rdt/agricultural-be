from app.mqtt.client import mqtt
from app.db import crud
from fastapi.concurrency import run_in_threadpool
import json
import logging

logger = logging.getLogger(__name__)

@mqtt.on_message()
async def on_mqtt_message(client, topic, payload, qos, properties):
    """
    Đây là hàm được gọi mỗi khi ESP32 gửi dữ liệu cảm biến.
    """
    logger.debug(f"[MQTT] Nhận dữ liệu từ topic '{topic}'")
    
    try:
        data_str = payload.decode('utf-8')
        sensor_data = json.loads(data_str)
        
        # Chạy hàm lưu CSDL (đồng bộ, dùng lock) trong một threadpool
        # để không làm nghẽn hàm on_message
        await run_in_threadpool(crud.save_sensor_data_from_mqtt, sensor_data)
        
    except Exception as e:
        logger.error(f"[MQTT] Lỗi xử lý tin nhắn: {e}", exc_info=True)