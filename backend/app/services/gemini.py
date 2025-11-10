import google.generativeai as genai
from app.core.config import settings, logger
import json
import logging

# Cấu hình Gemini 
try:
    genai.configure(api_key=settings.GEMINI_API_KEY)
    gemini_model = genai.GenerativeModel('models/gemini-2.5-flash')
    logger.info("Đã cấu hình Gemini model thành công.")
except Exception as e:
    logger.error(f"Lỗi khi cấu hình Gemini: {e}")
    gemini_model = None

async def analyze_irrigation_and_fertilizer(sensor_data: dict, weather_forecast: list):
    """
    Hàm này được gọi bởi bot (/analyst)
    (Đây là logic gốc của bạn, đã được chuyển sang async)
    """
    if not gemini_model:
        return {
            "optimal_irrigation_time": "Lỗi",
            "fertilizer_day": "Lỗi",
            "reason": "Lỗi cấu hình Gemini model."
        }

    # Prompt 
    prompt = f"""
    Dữ liệu cảm biến: Nhiệt độ {sensor_data.get('temperature')}°C, Độ ẩm không khí {sensor_data.get('humidity')}%, Độ ẩm đất {sensor_data.get('soil')}%.
    Dự báo thời tiết 5 ngày: {weather_forecast}.
    Đề xuất: Giờ tưới tối ưu, ngày bón phân. Trả về JSON: {{"optimal_irrigation_time": "giờ", "fertilizer_day": "ngày", "reason": "lý do"}}
    """
    
    try:
        # 
        response = await gemini_model.generate_content_async(prompt)
        
        #  dọn dẹp JSON 
        logger.debug(f"Gemini raw response: {response.text}")
        cleaned_text = response.text.strip().replace("```json", "").replace("```", "").strip()
        
        return json.loads(cleaned_text)
        
    except Exception as e:
        logger.error(f"Lỗi khi gọi Gemini (irrigation): {e}", exc_info=True)
        return {
            "optimal_irrigation_time": "Không xác định",
            "fertilizer_day": "Không xác định",
            "reason": f"Lỗi phân tích AI: {e}"
        }

async def analyze_tomato_disease(disease_name: str):
    """
    Hàm này được gọi bởi logic YOLO.
    (Đây là logic gốc của bạn, đã được chuyển sang async)
    """
    if not gemini_model:
        return "Lỗi cấu hình Gemini model."

    # Prompt 
    prompt = f"""
    Phân tích ngắn gọn về bệnh '{disease_name}' trên cây cà chua. Bao gồm:
    1. Mô tả triệu chứng chính (2-3 câu).
    2. Đề xuất phương pháp điều trị (ưu tiên biện pháp sinh học nếu có, sau đó đến hóa học thông dụng).

    Chỉ trả lời phần phân tích, không thêm lời chào.
    Ví dụ:
    Triệu chứng: ...
    Điều trị: ...
    """
    
    try:
        # Dùng 'generate_content_async'
        response = await gemini_model.generate_content_async(prompt)
        logger.info(f"Đã nhận phân tích bệnh '{disease_name}' từ Gemini.")
        
        analysis_text = response.text.strip().replace("```", "").strip()
        return analysis_text
        
    except Exception as e:
        logger.error(f"Lỗi khi gọi API Gemini phân tích bệnh '{disease_name}': {e}")
        return f"Lỗi khi phân tích bệnh '{disease_name}'."