import os
import json
import asyncio
import logging
from typing import List, Optional
import httpx
from app.models.schemas import TranscriptionResult, TimestampSegment
from app.services.gemini_client import (
    create_gemini_client,
    get_gemini_models,
    parse_json_response,
)

logger = logging.getLogger(__name__)

EXTENSION_MIME_MAP = {
    ".mp3": "audio/mpeg",
    ".mpeg": "audio/mpeg",
    ".wav": "audio/wav",
    ".wave": "audio/wav",
    ".m4a": "audio/mp4",
    ".mp4": "audio/mp4",
    ".ogg": "audio/ogg",
    ".oga": "audio/ogg",
    ".opus": "audio/ogg",
    ".aac": "audio/aac",
    ".webm": "audio/webm",
    ".flac": "audio/flac",
}


class STTService:
    def __init__(self):
        self.gemini_api_key = os.getenv("GEMINI_API_KEY")
        self.groq_api_key = os.getenv("GROQ_API_KEY")
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        self.gemini_models = get_gemini_models()

    def _resolve_mime_type(self, file_path: str, mime_type: str) -> str:
        ext = os.path.splitext(file_path)[1].lower()
        if ext in EXTENSION_MIME_MAP:
            return EXTENSION_MIME_MAP[ext]
        normalized = (mime_type or "").split(";")[0].strip().lower()
        if normalized in ("audio/mp3", "application/octet-stream", ""):
            return "audio/mpeg"
        if normalized in ("audio/x-wav", "audio/wave"):
            return "audio/wav"
        if normalized in ("audio/x-m4a", "audio/m4a"):
            return "audio/mp4"
        return normalized

    async def transcribe(self, file_path: str, filename: str, mime_type: str = "audio/mpeg") -> TranscriptionResult:
        file_id = os.path.splitext(filename)[0]

        if not os.path.exists(file_path) or os.path.getsize(file_path) == 0:
            raise ValueError("Tệp âm thanh rỗng hoặc không tồn tại.")

        has_any_key = any([self.groq_api_key, self.gemini_api_key, self.openai_api_key])
        last_error: Optional[Exception] = None

        # 1. Thử dùng Groq Whisper (Cực nhanh và chuẩn xác từng giây)
        if self.groq_api_key:
            try:
                logger.info("Đang phiên âm bằng Groq Whisper Large v3...")
                return await self._transcribe_groq(file_path, file_id, filename)
            except Exception as e:
                last_error = e
                logger.error(f"Lỗi phiên âm Groq Whisper: {e}. Thử phương án tiếp theo...")

        # 2. Thử dùng Gemini Multimodal Audio
        if self.gemini_api_key:
            try:
                logger.info("Đang phiên âm bằng Gemini Multimodal Audio...")
                return await self._transcribe_gemini(file_path, file_id, filename, mime_type)
            except Exception as e:
                last_error = e
                logger.error(f"Lỗi phiên âm Gemini: {e}. Thử phương án tiếp theo...")

        # 3. Thử dùng OpenAI Whisper
        if self.openai_api_key:
            try:
                logger.info("Đang phiên âm bằng OpenAI Whisper...")
                return await self._transcribe_openai(file_path, file_id, filename)
            except Exception as e:
                last_error = e
                logger.error(f"Lỗi phiên âm OpenAI Whisper: {e}")

        if has_any_key and last_error is not None:
            raise RuntimeError(f"Không thể phiên âm tệp âm thanh qua AI: {last_error}")

        # 4. Fallback mẫu chỉ khi chưa cấu hình bất kỳ API Key nào
        logger.warning("Chưa cấu hình API Key. Trả về dữ liệu thử nghiệm mẫu.")
        return self._mock_transcription(file_id, filename)

    async def _transcribe_groq(self, file_path: str, file_id: str, filename: str) -> TranscriptionResult:
        url = "https://api.groq.com/openai/v1/audio/transcriptions"
        headers = {"Authorization": f"Bearer {self.groq_api_key}"}
        
        async with httpx.AsyncClient(timeout=120.0) as client:
            with open(file_path, "rb") as f:
                files = {"file": (filename, f, "audio/mpeg")}
                data = {
                    "model": "whisper-large-v3",
                    "response_format": "verbose_json"
                }
                resp = await client.post(url, headers=headers, files=files, data=data)
                resp.raise_for_status()
                res_json = resp.json()

        full_text = res_json.get("text", "")
        duration = res_json.get("duration", 0.0)
        language = res_json.get("language", "vi")
        raw_segments = res_json.get("segments", [])
        
        segments = []
        for idx, seg in enumerate(raw_segments):
            segments.append(
                TimestampSegment(
                    id=idx + 1,
                    start=round(float(seg.get("start", 0.0)), 2),
                    end=round(float(seg.get("end", 0.0)), 2),
                    text=seg.get("text", "").strip(),
                    speaker=f"Speaker {seg.get('speaker', '1')}" if 'speaker' in seg else None
                )
            )

        return TranscriptionResult(
            file_id=file_id,
            filename=filename,
            duration_seconds=duration,
            language=language,
            full_text=full_text,
            segments=segments
        )

    async def _transcribe_gemini(self, file_path: str, file_id: str, filename: str, mime_type: str) -> TranscriptionResult:
        from google.genai import types

        client = create_gemini_client(self.gemini_api_key, timeout_ms=60000)

        normalized_mime = self._resolve_mime_type(file_path, mime_type)
        file_size = os.path.getsize(file_path)
        uploaded_file = None

        if file_size <= 15 * 1024 * 1024:
            with open(file_path, "rb") as f:
                audio_part = types.Part.from_bytes(data=f.read(), mime_type=normalized_mime)
        else:
            uploaded_file = await asyncio.to_thread(
                client.files.upload,
                file=file_path,
                config=types.UploadFileConfig(mime_type=normalized_mime),
            )
            audio_part = uploaded_file

        prompt = """
        Hãy chép lại lời nói (transcribe) từ tệp âm thanh này thật chính xác theo ngôn ngữ gốc của người nói.
        Trả về kết quả dưới dạng JSON tuân theo cấu trúc sau (không kèm markdown thừa):
        {
          "language": "en",
          "duration_seconds": 120.0,
          "full_text": "Toàn bộ văn bản...",
          "segments": [
            {
              "id": 1,
              "start": 0.0,
              "end": 3.5,
              "text": "Câu văn bản ở đoạn này...",
              "speaker": "Người nói 1"
            }
          ]
        }
        """

        config = types.GenerateContentConfig(
            response_mime_type="application/json",
            max_output_tokens=65536,
        )
        response = None
        last_error = None
        try:
            for model_name in self.gemini_models:
                try:
                    response = await asyncio.to_thread(
                        client.models.generate_content,
                        model=model_name,
                        contents=[audio_part, prompt],
                        config=config,
                    )
                    if response and response.text:
                        break
                except Exception as e:
                    last_error = e
                    logger.warning(f"Gemini transcription failed on {model_name}: {e}")
        finally:
            if uploaded_file and getattr(uploaded_file, "name", None):
                try:
                    await asyncio.to_thread(client.files.delete, name=uploaded_file.name)
                except Exception:
                    pass

        if not response or not response.text:
            raise last_error or RuntimeError("Gemini không trả về kết quả phiên âm.")

        data = parse_json_response(response.text)

        segments = []
        for i, s in enumerate(data.get("segments", []) or []):
            try:
                seg_id = int(s.get("id", i + 1))
            except (ValueError, TypeError):
                seg_id = i + 1
            segments.append(
                TimestampSegment(
                    id=seg_id,
                    start=float(s.get("start", 0.0) or 0.0),
                    end=float(s.get("end", 0.0) or 0.0),
                    text=str(s.get("text", "")).strip(),
                    speaker=s.get("speaker"),
                )
            )

        full_text = str(data.get("full_text", "") or "").strip()
        if not full_text and segments:
            full_text = " ".join(s.text for s in segments)

        return TranscriptionResult(
            file_id=file_id,
            filename=filename,
            duration_seconds=data.get("duration_seconds"),
            language=data.get("language", "vi"),
            full_text=full_text,
            segments=segments,
        )

    async def _transcribe_openai(self, file_path: str, file_id: str, filename: str) -> TranscriptionResult:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=self.openai_api_key)

        with open(file_path, "rb") as f:
            transcript = await client.audio.transcriptions.create(
                model="whisper-1",
                file=f,
                response_format="verbose_json"
            )

        segments = []
        raw_segments = getattr(transcript, 'segments', []) or []
        for idx, seg in enumerate(raw_segments):
            segments.append(
                TimestampSegment(
                    id=idx + 1,
                    start=round(float(seg.get('start', 0.0)), 2),
                    end=round(float(seg.get('end', 0.0)), 2),
                    text=seg.get('text', '').strip()
                )
            )

        return TranscriptionResult(
            file_id=file_id,
            filename=filename,
            duration_seconds=getattr(transcript, 'duration', None),
            language=getattr(transcript, 'language', 'vi'),
            full_text=getattr(transcript, 'text', ''),
            segments=segments
        )

    def _mock_transcription(self, file_id: str, filename: str) -> TranscriptionResult:
        return TranscriptionResult(
            file_id=file_id,
            filename=filename,
            duration_seconds=36.5,
            language="vi",
            full_text="Chào mừng các bạn đến với công cụ chuyển đổi giọng nói thành văn bản thông minh. Hệ thống tự động phân tích âm thanh, phiên âm với độ chính xác cao và chia mốc thời gian chi tiết. Ngoài ra, trợ lý AI sẽ tự động tóm tắt các ý trọng tâm, giải thích các thuật ngữ chuyên ngành và sẵn sàng giải đáp mọi thắc mắc của bạn về nội dung bài nói.",
            segments=[
                TimestampSegment(id=1, start=0.0, end=4.5, text="Chào mừng các bạn đến với công cụ chuyển đổi giọng nói thành văn bản thông minh.", speaker="Người nói 1"),
                TimestampSegment(id=2, start=4.6, end=11.2, text="Hệ thống tự động phân tích âm thanh, phiên âm với độ chính xác cao và chia mốc thời gian chi tiết.", speaker="Người nói 1"),
                TimestampSegment(id=3, start=11.5, end=21.0, text="Ngoài ra, trợ lý AI sẽ tự động tóm tắt các ý trọng tâm, giải thích các thuật ngữ chuyên ngành.", speaker="Người nói 2"),
                TimestampSegment(id=4, start=21.2, end=36.5, text="Và hệ thống luôn sẵn sàng giải đáp mọi thắc mắc của bạn về toàn bộ nội dung bài nói.", speaker="Người nói 2")
            ]
        )
