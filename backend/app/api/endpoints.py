import os
import uuid
import shutil
import asyncio
from typing import List, Optional
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.models.schemas import (
    TranscriptionResult,
    SummaryResult,
    KeywordsResult,
    TranslationResult,
    ChatRequest,
    ChatResponse,
    ProcessAllResponse,
    TimestampSegment
)
from app.services.stt_service import STTService
from app.services.ai_service import AIService, SUPPORTED_LANGUAGES

router = APIRouter(prefix="/api", tags=["Audio & AI Intelligence"])

stt_service = STTService()
ai_service = AIService()

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


class TextOnlyRequest(BaseModel):
    full_text: str


class TranslateApiRequest(BaseModel):
    full_text: str
    segments: List[TimestampSegment] = []
    target_language: str = "en"


@router.post("/transcribe", response_model=TranscriptionResult)
async def transcribe_audio(file: UploadFile = File(...)):
    """Tải lên file âm thanh và chuyển đổi thành văn bản có timestamps"""
    try:
        original_name = os.path.basename(file.filename or "audio.mp3")
        saved_filename = f"{uuid.uuid4().hex[:12]}_{original_name}"
        file_path = os.path.join(UPLOAD_DIR, saved_filename)

        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        if os.path.getsize(file_path) == 0:
            raise HTTPException(status_code=400, detail="Tệp âm thanh trống (0 bytes).")

        result = await stt_service.transcribe(
            file_path=file_path,
            filename=saved_filename,
            mime_type=file.content_type or "audio/mpeg"
        )
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi phiên âm: {str(e)}")


@router.post("/summarize", response_model=SummaryResult)
async def summarize_text(req: TextOnlyRequest):
    """Tóm tắt văn bản và trích xuất hành động/quyết định chính"""
    return await ai_service.summarize(req.full_text)


@router.post("/extract-keywords", response_model=KeywordsResult)
async def extract_keywords(req: TextOnlyRequest):
    """Trích xuất từ khóa, thuật ngữ chuyên ngành quan trọng kèm định nghĩa"""
    return await ai_service.extract_keywords(req.full_text)


@router.get("/languages")
async def get_supported_languages():
    """Danh sách ngôn ngữ hỗ trợ dịch thuật"""
    return {"languages": SUPPORTED_LANGUAGES}


@router.post("/translate", response_model=TranslationResult)
async def translate_text(req: TranslateApiRequest):
    """Dịch thuật văn bản và các phân đoạn sang ngôn ngữ đích"""
    try:
        return await ai_service.translate(req.full_text, req.segments, req.target_language)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi dịch thuật: {str(e)}")


@router.post("/chat", response_model=ChatResponse)
async def chat_with_transcript(req: ChatRequest):
    """Trợ lý AI hỏi đáp, phân tích nội dung bài nói kèm trích dẫn mốc thời gian"""
    return await ai_service.chat(req.question, req.full_text, req.segments, req.history)


@router.post("/process-all", response_model=ProcessAllResponse)
async def process_all_in_one(
    file: UploadFile = File(...),
    target_language: Optional[str] = Form(None)
):
    """Pipeline 1 chạm: Upload file âm thanh -> Transcribe -> (Tóm tắt + Từ khóa + Dịch thuật song song)"""
    try:
        original_name = os.path.basename(file.filename or "audio.mp3")
        saved_filename = f"{uuid.uuid4().hex[:12]}_{original_name}"
        file_path = os.path.join(UPLOAD_DIR, saved_filename)

        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        if os.path.getsize(file_path) == 0:
            raise HTTPException(status_code=400, detail="Tệp âm thanh trống (0 bytes).")

        # 1. Phiên âm Audio -> Text
        transcription = await stt_service.transcribe(
            file_path=file_path,
            filename=saved_filename,
            mime_type=file.content_type or "audio/mpeg"
        )

        # 2, 3, 4. Tóm tắt, Trích xuất thuật ngữ, và Dịch thuật chạy song song
        tasks = [
            ai_service.summarize(transcription.full_text),
            ai_service.extract_keywords(transcription.full_text),
        ]
        if target_language:
            tasks.append(
                ai_service.translate(
                    transcription.full_text,
                    transcription.segments,
                    target_language,
                )
            )

        results = await asyncio.gather(*tasks, return_exceptions=True)

        summary = (
            results[0]
            if not isinstance(results[0], Exception)
            else SummaryResult(
                overview=f"Không thể tạo tóm tắt tự động: {results[0]}",
                key_points=[],
                action_items=[],
            )
        )
        keywords = (
            results[1]
            if not isinstance(results[1], Exception)
            else KeywordsResult(keywords=[])
        )

        translation = None
        if target_language:
            trans_res = results[2]
            if not isinstance(trans_res, Exception):
                translation = trans_res
            else:
                translation = TranslationResult(
                    target_language=target_language,
                    translated_full_text=f"Không thể dịch tự động: {trans_res}",
                    translated_segments=[],
                )

        return ProcessAllResponse(
            transcription=transcription,
            summary=summary,
            keywords=keywords,
            translation=translation,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi xử lý quy trình: {str(e)}")


@router.get("/audio/{filename}")
async def get_audio_file(filename: str):
    """Lấy file audio đã lưu để client phát âm thanh đồng bộ"""
    file_path = os.path.join(UPLOAD_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Không tìm thấy file âm thanh")
    return FileResponse(file_path)
