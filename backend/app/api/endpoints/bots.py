from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from app.db import crud
from app.services import gemini, weather, telegram
from app.core.config import logger

router = APIRouter()

@router.post("/telegram/webhook")
async def telegram_webhook(request: Request):
    """
    Đây là endpoint mà Telegram sẽ gọi.
    Logic cũ của bạn được giữ nguyên.
    """
    try:
        data = await request.json()
        logger.info(f"Nhận được webhook Telegram: {data}")
        
        if "message" not in data or "text" not in data["message"]:
            return {"status": "ok", "message": "Không phải tin nhắn văn bản"}

        command = data["message"]["text"]
        chat_id = data["message"]["chat"]["id"]
        
        if command == "/analyst":
            logger.info(f"Bot xử lý lệnh /analyst từ chat_id: {chat_id}")
            
            # Lấy data (đồng bộ) trong threadpool
            row = await run_in_threadpool(crud.get_latest_data_for_bot)
            
            if row:
                sensor_data = {
                    "temperature": row["temperature"],
                    "humidity": row["humidity"],
                    "soil": row["soil"]
                }
                
                # Gọi các API (bất đồng bộ)
                forecast = await weather.get_weather_forecast()
                analysis = await gemini.analyze_irrigation_and_fertilizer(sensor_data, forecast)
                
                message = (
                    f"*Phân tích tưới tiêu*\n"
                    f"- Độ ẩm đất: {sensor_data['soil']}%\n"
                    f"- Nhiệt độ: {sensor_data['temperature']}°C\n"
                    f"- Độ ẩm không khí: {sensor_data['humidity']}%\n\n"
                    f"*Đề xuất từ Gemini:*\n"
                    f"- Giờ tưới tối ưu: {analysis.get('optimal_irrigation_time', 'N/A')}\n"
                    f"- Ngày bón phân: {analysis.get('fertilizer_day', 'N/A')}\n"
                    f"- Lý do: {analysis.get('reason', 'N/A')}"
                )
                await telegram.send_telegram_message(message, chat_id=str(chat_id))
            else:
                await telegram.send_telegram_message("Không có dữ liệu cảm biến gần đây.", chat_id=str(chat_id))
        
       
        
        return {"status": "ok"}
        
    except Exception as e:
        logger.error(f"Lỗi khi xử lý webhook Telegram: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Lỗi server")