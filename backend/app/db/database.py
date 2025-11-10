import sqlite3
from threading import Lock
from app.core.config import settings, logger 


db_lock = Lock()

capture_state = {"capture_requested": False}

def init_db():
    """
    Hàm này tạo file CSDL (data.db) và bảng (sensor_data) nếu chưa có.
    Nó được gọi một lần khi FastAPI khởi động.
    """
    try:
        # Dùng db_lock để đảm bảo an toàn
        with db_lock:
            conn = sqlite3.connect(settings.DB_FILE)
            c = conn.cursor()
            
            # Logic tạo bảng 
            c.execute('''CREATE TABLE IF NOT EXISTS sensor_data
                         (id INTEGER PRIMARY KEY AUTOINCREMENT,
                          timestamp TEXT,
                          temperature REAL,
                          humidity REAL,
                          soil REAL,
                          pump_status INTEGER,
                          mode TEXT,
                          low_threshold INTEGER,
                          high_threshold INTEGER)''')
            conn.commit()
            conn.close()
        logger.info(f"Đã khởi tạo database thành công: {settings.DB_FILE}")
        
    except Exception as e:
        logger.error(f"Lỗi nghiêm trọng khi khởi tạo database: {e}")
        raise