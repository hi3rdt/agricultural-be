from fastapi import APIRouter
from .endpoints import dashboard, camera, bots

api_router = APIRouter()

# Thêm router của Dashboard (GET /data, GET /latest, POST /control)
api_router.include_router(dashboard.router, tags=["Dashboard"])

# Thêm router của Camera (POST /upload-image-raw, POST /api/capture-request, GET /cam-command, ...)
api_router.include_router(camera.router, tags=["Camera"])

# Thêm router của Bot (POST /telegram/webhook)
api_router.include_router(bots.router, tags=["Bots"])