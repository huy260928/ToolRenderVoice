import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))

from app.api.endpoints import router as api_router

app = FastAPI(
    title="Audio-to-Text AI Intelligence Engine",
    description="Hệ thống chuyển đổi giọng nói thành văn bản, dịch thuật đa ngôn ngữ, tóm tắt và trợ lý AI hỏi đáp đa nền tảng.",
    version="1.0.0"
)

# Cấu hình CORS để ứng dụng chạy mượt trên Web, Flutter Desktop, Mobile
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)

# Mount static files and Web UI
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/")
    async def serve_ui():
        return FileResponse(os.path.join(STATIC_DIR, "index.html"))



if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    host = os.getenv("HOST", "0.0.0.0")
    uvicorn.run("main:app", host=host, port=port, reload=True)
