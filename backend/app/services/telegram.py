import httpx
from app.core.config import settings, logger
from datetime import datetime
import os
import asyncio
from fastapi.concurrency import run_in_threadpool


from app.db import crud
from app.services import gemini, weather

#  GỬI TIN NHẮN 
async def send_telegram_message(message: str, chat_id: str = settings.TELEGRAM_CHAT_ID):
    """
    Gửi một tin nhắn văn bản (plain text) đến Telegram.
    (Đã loại bỏ parse_mode="Markdown" để tránh lỗi với JSON của Gemini)
    """
    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    
    
    payload = {"chat_id": chat_id, "text": message} 
    
    try:
        
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, timeout=10.0)
        
        if response.status_code == 200:
            logger.info(f"Đã gửi tin nhắn Telegram tới chat_id: {chat_id}")
        else:
            logger.error(f"Gửi tin nhắn Telegram thất bại: {response.text}")
            
    except Exception as e:
        logger.error(f"Lỗi nghiêm trọng khi gửi tin nhắn Telegram: {e}", exc_info=True)

#  GỬI ẢNH 
async def send_telegram_photo(image_path: str, caption: str, chat_id: str = settings.TELEGRAM_CHAT_ID):
    """
    Gửi một bức ảnh (từ file_path) và chú thích đến Telegram.
    (Giữ lại Markdown cho caption ảnh)
    """
    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendPhoto"
    payload = {'chat_id': chat_id, 'caption': caption, 'parse_mode': 'Markdown'}
    
    try:
       
        if not os.path.exists(image_path):
            logger.error(f"Không tìm thấy file ảnh để gửi: {image_path}")
            await send_telegram_message(f"LỖI: Không tìm thấy file ảnh {image_path}", chat_id)
            return

        
        with open(image_path, "rb") as photo_file:
            files = {'photo': photo_file}
            
            async with httpx.AsyncClient() as client:
                
                response = await client.post(url, data=payload, files=files, timeout=30.0) 
        
        if response.status_code == 200:
            logger.info(f"Gửi ảnh Telegram thành công: {image_path}")
        else:
            logger.error(f"Gửi ảnh Telegram thất bại: {response.text}")
            
    except Exception as e:
        logger.error(f"Lỗi nghiêm trọng khi gửi ảnh Telegram: {e}", exc_info=True)

#  XỬ LÝ LỆNH BOT -
async def handle_update(message_data: dict):
    """
    Xử lý logic khi nhận được tin nhắn (lấy từ logic webhook cũ).
    """
    try:
        if "message" not in message_data or "text" not in message_data["message"]:
            return 

        command = message_data["message"]["text"]
        chat_id = message_data["message"]["chat"]["id"]
        
        if command == "/analyst":
            logger.info(f"Bot xử lý lệnh /analyst từ chat_id: {chat_id}")
            
            
            row = await run_in_threadpool(crud.get_latest_data_for_bot)
            
            if row:
                sensor_data = {
                    "temperature": row["temperature"], 
                    "humidity": row["humidity"], 
                    "soil": row["soil"]
                }
                
                
                forecast = await weather.get_weather_forecast()
                analysis = await gemini.analyze_irrigation_and_fertilizer(sensor_data, forecast)
                
               
                message = (
                    f"Phân tích tưới tiêu\n"
                    f"- Độ ẩm đất: {sensor_data['soil']}%\n"
                    f"- Nhiệt độ: {sensor_data['temperature']}°C\n"
                    f"- Độ ẩm không khí: {sensor_data['humidity']}%\n\n"
                    f"Đề xuất từ Gemini:\n"
                    f"- Giờ tưới tối ưu: {analysis.get('optimal_irrigation_time', 'N/A')}\n"
                    f"- Ngày bón phân: {analysis.get('fertilizer_day', 'N/A')}\n"
                    f"- Lý do: {analysis.get('reason', 'N/A')}"
                )
                await send_telegram_message(message, chat_id=str(chat_id))
            else:
                await send_telegram_message("Không có dữ liệu cảm biến gần đây.", chat_id=str(chat_id))
        
        elif command == "/start":
             await send_telegram_message("Chào mừng! Gõ /analyst để xem phân tích.", chat_id=str(chat_id))
        
        

    except Exception as e:
        logger.error(f"Lỗi khi xử lý update từ Telegram: {e}", exc_info=True)

#  POLLING 
async def start_polling():
    """
    Chạy vòng lặp vô tận (chạy ngầm) để hỏi Telegram xem có tin nhắn mới không.
    (Dùng cho local dev)
    """
    offset = 0 
    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/getUpdates"
    
    
    try:
        async with httpx.AsyncClient() as client:
            await client.get(f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/setWebhook?url=")
        logger.info("Đã xóa Webhook cũ (nếu có), bắt đầu Polling...")
    except Exception as e:
        logger.warning(f"Không thể xóa webhook (có thể do mạng): {e}")

    
    while True:
        try:
            async with httpx.AsyncClient() as client:
                
                response = await client.get(f"{url}?offset={offset}&timeout=60", timeout=70.0) 
            
            if response.status_code == 200:
                updates = response.json().get("result", [])
                
                if updates:
                    for update in updates:
                        
                        await handle_update(update)
                       
                        offset = update["update_id"] + 1 
            elif response.status_code == 409:
                 logger.error(f"Lỗi 409 Conflict. Đang thử xóa lại Webhook...")
                 
                 async with httpx.AsyncClient() as client:
                     await client.get(f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/setWebhook?url=")
                 await asyncio.sleep(5)
            else:
                logger.error(f"Telegram getUpdates lỗi: {response.text}")
                await asyncio.sleep(10) 

        except httpx.ReadTimeout:
            
            logger.debug("Telegram Polling timeout (chờ tin nhắn mới), lặp lại...")
            continue
        except Exception as e:
            logger.error(f"Lỗi nghiêm trọng trong Telegram Polling: {e}", exc_info=True)
            await asyncio.sleep(30) 

# ---  SET WEBHOOK  phòng khi deploy ---
async def set_webhook():
    """
    Hàm này nói cho Telegram "Hãy gửi tin nhắn (updates) đến URL này".
    (Dùng khi deploy lên Render)
    """
    # API webhook phải trỏ đúng /api/telegram/webhook (theo router mới)
    webhook_url = f"{settings.APP_BASE_URL}/api/telegram/webhook"
    api_url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/setWebhook?url={webhook_url}"
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(api_url)
        
        if response.status_code == 200:
            logger.info(f"Đã cài đặt Telegram webhook thành công: {response.text}")
        else:
            logger.error(f"Cài đặt Telegram webhook thất bại: {response.text}")
            
    except Exception as e:
        logger.error(f"Lỗi nghiêm trọng khi cài đặt webhook: {e}", exc_info=True)