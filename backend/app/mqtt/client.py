from gmqtt import Client as MQTTClient
from app.core.config import settings, logger
import ssl
import json
from fastapi.concurrency import run_in_threadpool



def on_mqtt_connect(client, flags, rc, properties):
    """
    Hàm này được gọi khi kết nối MQTT thành công.
    """
    logger.info(f"[MQTT] Đã kết nối tới {settings.MQTT_BROKER_HOST} (code: {rc})")
    client.subscribe(settings.MQTT_SENSOR_TOPIC, qos=0)

async def on_mqtt_message(client, topic, payload, qos, properties):
    """
    Đây là hàm được gọi mỗi khi ESP32 gửi dữ liệu cảm biến.
    """
    
    from app.db import crud 
    
    logger.debug(f"[MQTT] Nhận dữ liệu từ topic '{topic}'")
    try:
        data_str = payload.decode('utf-8')
        sensor_data = json.loads(data_str)
        # Chạy hàm lưu CSDL (đồng bộ) trong một thread riêng
        await run_in_threadpool(crud.save_sensor_data_from_mqtt, sensor_data)
    except Exception as e:
        logger.error(f"[MQTT] Lỗi xử lý tin nhắn: {e}", exc_info=True)

def on_mqtt_disconnect(client, packet, exc=None):
    """
    Hàm này được gọi khi mất kết nối.
    """
    logger.warning("[MQTT] Đã ngắt kết nối MQTT.")

def on_mqtt_subscribe(client, mid, qos, properties):
    """
    Hàm này được gọi khi đăng ký topic thành công.
    """
    logger.info(f"[MQTT] Đã đăng ký (subscribe) topic: {settings.MQTT_SENSOR_TOPIC}")



def register_mqtt_handlers(client: MQTTClient):
    """
    Đăng ký (register) tất cả các hàm xử lý sự kiện
    bằng cách gán trực tiếp, thay vì dùng decorator.
    """
    
    
    client.on_connect = on_mqtt_connect
    client.on_message = on_mqtt_message
    client.on_disconnect = on_mqtt_disconnect
    client.on_subscribe = on_mqtt_subscribe
    



async def connect_to_mqtt(client: MQTTClient):
    """
    Hàm này được gọi bởi main.py khi server khởi động.
    """
    try:
        client.set_auth_credentials(settings.MQTT_USERNAME, settings.MQTT_PASSWORD)
        context = ssl.create_default_context()
        await client.connect(
            settings.MQTT_BROKER_HOST,
            settings.MQTT_BROKER_PORT,
            ssl=context,
            version=5 
        )
    except Exception as e:
        logger.critical(f"[MQTT] KHÔNG THỂ KẾT NỐI BROKER: {e}", exc_info=True)

async def disconnect_from_mqtt(client: MQTTClient):
    """
    Hàm này được gọi bởi main.py khi server tắt.
    """
    await client.disconnect()