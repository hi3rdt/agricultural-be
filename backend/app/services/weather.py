import httpx  
from datetime import datetime
from app.core.config import settings, logger  

async def get_weather_forecast(lat: float = 10.8231, lon: float = 106.6297):
    """
    Hàm này gọi API OpenWeather.
    (Đây là logic gốc của bạn, đã được chuyển sang async)
    """
    url = f"http://api.openweathermap.org/data/2.5/forecast?lat={lat}&lon={lon}&appid={settings.OPENWEATHER_API_KEY}&units=metric"
    
    try:
       
        async with httpx.AsyncClient() as client:
            response = await client.get(url, timeout=10.0)
        
        if response.status_code == 200:
            data = response.json()
            # Logic xử lý của bạn được giữ nguyên
            return [{"date": datetime.fromtimestamp(item["dt"]).strftime("%Y-%m-%d"),
                     "temp": item["main"]["temp"],
                     "humidity": item["main"]["humidity"],
                     "rain_prob": item.get("pop", 0) * 100} for item in data["list"][:5 * 8]]
        else:
            logger.error(f"Lỗi OpenWeather API: {response.status_code} - {response.text}")
            return []
    except Exception as e:
        logger.error(f"Lỗi nghiêm trọng khi gọi OpenWeather: {e}", exc_info=True)
        return [] 