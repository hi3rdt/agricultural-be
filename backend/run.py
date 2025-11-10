import uvicorn
import os

if __name__ == "__main__":
    # Đảm bảo bạn đang chạy từ thư mục gốc
    # Đặt port từ .env hoặc mặc định 8080
    port = int(os.environ.get("PORT", 8080))
    
    uvicorn.run(
        "app.main:app",  
        host="0.0.0.0",  
        port=port,
        reload=False      
    )