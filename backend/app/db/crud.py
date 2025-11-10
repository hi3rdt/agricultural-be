import sqlite3
from datetime import datetime
from app.core.config import settings, logger
from app.db.database import db_lock
from app.db.models import ControlRequest
import os

# ---  MQTT Handler ---
def save_sensor_data_from_mqtt(data: dict):
   
    try:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with db_lock:
            conn = sqlite3.connect(settings.DB_FILE)
            c = conn.cursor()
            
            # Lấy trạng thái control mới nhất
            c.execute("SELECT mode, low_threshold, high_threshold FROM sensor_data ORDER BY id DESC LIMIT 1")
            result = c.fetchone()
            
            if result:
                mode = result[0] if result[0] else "automatic"
                low_threshold = result[1] if result[1] is not None else 30
                high_threshold = result[2] if result[2] is not None else 70
            else:
                mode = "automatic"
                low_threshold = 30
                high_threshold = 70
            
            c.execute('''INSERT INTO sensor_data 
                         (timestamp, temperature, humidity, soil, pump_status, mode, low_threshold, high_threshold)
                         VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                      (timestamp, data.get('temperature'), data.get('humidity'), data.get('soil'), 
                       int(data.get('pump_status')), mode, low_threshold, high_threshold))
            conn.commit()
            conn.close()
        logger.info(f"MQTT -> Đã lưu CSDL: {data}")
    except Exception as e:
        logger.error(f"MQTT -> Lỗi khi lưu CSDL: {e}", exc_info=True)

# --- Các hàm cho Dashboard  ---
def get_paginated_data(limit: int, offset: int):
    with db_lock:
        conn = sqlite3.connect(settings.DB_FILE)
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM sensor_data")
        total = c.fetchone()[0]
        c.execute('''SELECT timestamp, temperature, humidity, soil, pump_status, 
                     mode, low_threshold, high_threshold 
                     FROM sensor_data ORDER BY id ASC LIMIT ? OFFSET ?''', 
                  (limit, offset))
        records = c.fetchall()
        conn.close()
    headers = ["Timestamp", "Temperature (°C)", "Humidity (%)", "Soil Humidity (%)", 
               "Pump Status", "Mode", "Low Threshold (%)", "High Threshold (%)"]
    return {"headers": headers, "records": records, "total": total}

def get_latest_sensor_data():
    with db_lock:
        conn = sqlite3.connect(settings.DB_FILE)
        c = conn.cursor()
        c.execute('''SELECT timestamp, temperature, humidity, soil, pump_status 
                     FROM sensor_data 
                     WHERE temperature IS NOT NULL  
                     ORDER BY id DESC LIMIT 1''')
        latest_record = c.fetchone()
        conn.close()
    if not latest_record:
        return {"message": "Chưa có dữ liệu"}
    return {
        "timestamp": latest_record[0], "temperature": latest_record[1],
        "humidity": latest_record[2], "soil": latest_record[3],
        "pump_status": bool(latest_record[4])
    }

def save_control_request(request: ControlRequest):
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with db_lock:
        conn = sqlite3.connect(settings.DB_FILE)
        c = conn.cursor()
        c.execute('''INSERT INTO sensor_data 
                     (timestamp, temperature, humidity, soil, pump_status, mode, low_threshold, high_threshold)
                     VALUES (?, NULL, NULL, NULL, ?, ?, ?, ?)''',
                  (timestamp, int(request.pump_status), request.mode, 
                   request.low_threshold, request.high_threshold))
        conn.commit()
        conn.close()
    logger.info(f"Đã lưu lệnh Control vào CSDL: {request.dict()}")



def get_latest_data_for_bot():
    """
    Hàm này được gọi bởi bot (/analyst) để lấy dữ liệu cho Gemini.
    (Logic cũ từ /telegram/webhook)
    """
    with db_lock:
        conn = sqlite3.connect(settings.DB_FILE)
        
        conn.row_factory = sqlite3.Row 
        c = conn.cursor()
        
       
        c.execute('''SELECT * FROM sensor_data 
                     WHERE temperature IS NOT NULL 
                     ORDER BY id DESC LIMIT 1''')
        row = c.fetchone()
        conn.close()
    if row:
        logger.info(f"Bot lấy dữ liệu CSDL cho Gemini: {dict(row)}")
        return dict(row)  
    logger.warning("Bot không tìm thấy dữ liệu cảm biến nào cho /analyst.")
    return None

def get_image_gallery():
    """
    Hàm này lấy danh sách ảnh (logic cũ từ /api/images)
    """
    images_list = []
    try:
        files = [f for f in os.listdir(settings.UPLOAD_DIRECTORY) 
                 if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
        
        # Sắp xếp file theo thời gian sửa đổi (mới nhất trước)
        files.sort(
            key=lambda f: os.path.getmtime(os.path.join(settings.UPLOAD_DIRECTORY, f)),
            reverse=True
        )
        
        for f in files:
            file_path = os.path.join(settings.UPLOAD_DIRECTORY, f)
            stat = os.stat(file_path)
            images_list.append({
                "id": f, 
                "url": f"/images/{f}", # URL mà Next.js có thể gọi
                "timestamp": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                "size": round(stat.st_size / 1024, 1) # KB
            })
        logger.info(f"Truy xuất thư viện, tìm thấy {len(images_list)} ảnh.")
        return images_list
        
    except Exception as e:
        logger.error(f"Lỗi khi lấy danh sách ảnh: {e}", exc_info=True)
        return [] # Luôn trả về list rỗng nếu có lỗi

def delete_image_file(filename: str):
    """
    Hàm này xóa 1 file ảnh (logic cũ từ /api/images/{filename})
    """
    try:
        # Ngăn chặn lỗi bảo mật (path traversal)
        if ".." in filename or "/" in filename or "\\" in filename:
            logger.warning(f"Từ chối xóa file, tên không hợp lệ: {filename}")
            return 400, "Tên file không hợp lệ."
            
        file_path = os.path.join(settings.UPLOAD_DIRECTORY, filename)
        
        if os.path.exists(file_path):
            os.remove(file_path)
            logger.info(f"Đã xóa ảnh: {filename}")
            return 200, "Xóa ảnh thành công"
        else:
            logger.warning(f"Không tìm thấy ảnh để xóa: {filename}")
            return 404, "Không tìm thấy ảnh"
            
    except Exception as e:
        logger.error(f"Lỗi khi xóa ảnh: {e}", exc_info=True)
        return 500, "Lỗi server khi xóa ảnh."