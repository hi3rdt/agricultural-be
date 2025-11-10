from ultralytics import YOLO
from fastapi.concurrency import run_in_threadpool
from app.core.config import settings, logger
from app.services import gemini, telegram  
import os
from datetime import datetime

# Biến toàn cục để giữ model, được load 1 lần khi khởi động
yolo_model = None

def load_yolo_model():
    """
    Hàm này được gọi 1 lần duy nhất trong file main.py khi server khởi động.
    """
    global yolo_model
    try:
        if os.path.exists(settings.YOLO_MODEL_PATH):
            yolo_model = YOLO(settings.YOLO_MODEL_PATH)
            logger.info(f"Đã tải model YOLO thành công từ: {settings.YOLO_MODEL_PATH}")
        else:
            logger.warning(f"Không tìm thấy model YOLO tại: {settings.YOLO_MODEL_PATH}. Chức năng nhận diện bệnh sẽ bị tắt.")
    except Exception as e:
        logger.error(f"Lỗi khi tải model YOLO: {e}", exc_info=True)
        yolo_model = None

async def predict_and_notify(file_path: str):
    """
    Hàm này được gọi bởi API camera sau khi ảnh được lưu.
    Nó chạy AI, gọi Gemini, và gửi thông báo Telegram.
    (Đây là logic gốc của bạn)
    """
    if not yolo_model:
        logger.warning("Bỏ qua nhận diện YOLO (model chưa được tải).")
        
        await telegram.send_telegram_photo(file_path, f"Ảnh mới từ camera (AI nhận diện đang tắt) - {datetime.now().strftime('%H:%M:%S')}")
        return

    try:
        
        results = await run_in_threadpool(yolo_model.predict, file_path)

        if not results or not results[0].boxes:
            logger.warning("Model YOLO không phát hiện đối tượng nào trong ảnh.")
            await telegram.send_telegram_photo(file_path, "Ảnh mới (Không phát hiện đối tượng)")
            return

        
        detected_disease = False
        disease_name = "N/A"
        confidence = 0.0

        for box in results[0].boxes:
            confidence = box.conf[0].item() 
            class_id = int(box.cls[0])
            disease_name = yolo_model.names[class_id]
            logger.info(f"YOLO Detection: '{disease_name}' với độ tin cậy {confidence:.2f}")

            
            if "healthy" not in disease_name.lower() and confidence > 0.5:
                detected_disease = True
                
               
                disease_analysis = await gemini.analyze_tomato_disease(disease_name)

                
                caption = (f"🚨 *CẢNH BÁO BỆNH CÀ CHUA* 🚨\n\n"
                           f"Phát hiện: *{disease_name}*\n"
                           f"Độ tin cậy: *{confidence*100:.1f}%*\n"
                           f"Thời gian: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                await telegram.send_telegram_photo(file_path, caption)
                
                # Gửi tin nhắn phân tích
                analysis_message = (f"--- Phân Tích & Điều Trị ---\n{disease_analysis}")
                
                if len(analysis_message) > 4096:
                    analysis_message = analysis_message[:4090] + "..."
                await telegram.send_telegram_message(analysis_message)

                break # Chỉ xử lý bệnh đầu tiên tìm thấy

        # Nếu chạy hết vòng lặp mà không phát hiện bệnh
        if not detected_disease:
            first_detection = results[0].boxes[0]
            disease_name = yolo_model.names[int(first_detection.cls[0])]
            confidence = first_detection.conf[0].item()
            logger.info(f"Cây khỏe mạnh: {disease_name}")
            
            caption = (f" *KIỂM TRA CÂY* \n\n"
                       f"Kết quả: *{disease_name}* (Conf: {confidence*100:.1f}%)\n"
                       f"Thời gian: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            await telegram.send_telegram_photo(file_path, caption)

    except Exception as e:
        logger.error(f"Lỗi khi chạy model YOLO: {e}", exc_info=True)
        await telegram.send_telegram_photo(file_path, "Ảnh mới từ camera (LỖI PHÂN TÍCH AI)")