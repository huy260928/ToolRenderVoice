import os
import json
import asyncio
import logging
from typing import List
from app.models.schemas import (
    SummaryResult,
    KeywordsResult,
    KeywordItem,
    TranslationResult,
    TimestampSegment,
    ChatResponse,
    ChatCitation,
    ChatMessage
)
from app.services.gemini_client import (
    create_gemini_client,
    get_gemini_models,
    parse_json_response,
)

logger = logging.getLogger(__name__)

SUPPORTED_LANGUAGES = [
    {"code": "vi", "name": "Tiếng Việt (Vietnamese)", "group": "Phổ biến & Châu Á"},
    {"code": "en", "name": "Tiếng Anh (English)", "group": "Phổ biến & Châu Á"},
    {"code": "zh", "name": "Tiếng Trung - Giản thể (Simplified Chinese)", "group": "Phổ biến & Châu Á"},
    {"code": "zh-TW", "name": "Tiếng Trung - Phồn thể (Traditional Chinese)", "group": "Phổ biến & Châu Á"},
    {"code": "ja", "name": "Tiếng Nhật (Japanese)", "group": "Phổ biến & Châu Á"},
    {"code": "ko", "name": "Tiếng Hàn (Korean)", "group": "Phổ biến & Châu Á"},
    {"code": "th", "name": "Tiếng Thái (Thai)", "group": "Phổ biến & Châu Á"},
    {"code": "id", "name": "Tiếng Indonesia (Indonesian)", "group": "Phổ biến & Châu Á"},
    {"code": "ms", "name": "Tiếng Malaysia (Malay)", "group": "Phổ biến & Châu Á"},
    {"code": "hi", "name": "Tiếng Hindi (Hindi)", "group": "Phổ biến & Châu Á"},
    {"code": "km", "name": "Tiếng Campuchia / Khmer (Khmer)", "group": "Phổ biến & Châu Á"},
    {"code": "lo", "name": "Tiếng Lào (Lao)", "group": "Phổ biến & Châu Á"},
    {"code": "tl", "name": "Tiếng Philippines / Tagalog (Filipino)", "group": "Phổ biến & Châu Á"},
    {"code": "fr", "name": "Tiếng Pháp (French)", "group": "Châu Âu & Châu Mỹ"},
    {"code": "de", "name": "Tiếng Đức (German)", "group": "Châu Âu & Châu Mỹ"},
    {"code": "es", "name": "Tiếng Tây Ban Nha (Spanish)", "group": "Châu Âu & Châu Mỹ"},
    {"code": "pt", "name": "Tiếng Bồ Đào Nha (Portuguese)", "group": "Châu Âu & Châu Mỹ"},
    {"code": "it", "name": "Tiếng Ý (Italian)", "group": "Châu Âu & Châu Mỹ"},
    {"code": "ru", "name": "Tiếng Nga (Russian)", "group": "Châu Âu & Châu Mỹ"},
    {"code": "uk", "name": "Tiếng Ukraine (Ukrainian)", "group": "Châu Âu & Châu Mỹ"},
    {"code": "nl", "name": "Tiếng Hà Lan (Dutch)", "group": "Châu Âu & Châu Mỹ"},
    {"code": "pl", "name": "Tiếng Ba Lan (Polish)", "group": "Châu Âu & Châu Mỹ"},
    {"code": "sv", "name": "Tiếng Thụy Điển (Swedish)", "group": "Châu Âu & Châu Mỹ"},
    {"code": "tr", "name": "Tiếng Thổ Nhĩ Kỳ (Turkish)", "group": "Châu Âu & Châu Mỹ"},
    {"code": "ar", "name": "Tiếng Ả Rập (Arabic)", "group": "Trung Đông"},
]

LANGUAGE_MAP = {item["code"].lower(): item["name"] for item in SUPPORTED_LANGUAGES}

class AIService:
    def __init__(self):
        self.gemini_api_key = os.getenv("GEMINI_API_KEY")
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        self.gemini_models = get_gemini_models()

    def _call_llm_sync(self, prompt: str, system_instruction: str = "") -> str:
        # Ưu tiên Gemini qua google-genai SDK với timeout & retry giới hạn
        if self.gemini_api_key:
            from google.genai import types

            client = create_gemini_client(self.gemini_api_key, timeout_ms=30000)
            config = types.GenerateContentConfig(
                system_instruction=system_instruction if system_instruction else None,
                response_mime_type="application/json",
                temperature=0.3,
                max_output_tokens=16384,
            )
            for model_name in self.gemini_models:
                try:
                    response = client.models.generate_content(
                        model=model_name,
                        contents=prompt,
                        config=config,
                    )
                    if response and response.text:
                        return response.text.strip()
                except Exception as e:
                    logger.warning(f"Gemini call failed on {model_name}: {e}")

        # Thử OpenAI
        if self.openai_api_key:
            try:
                from openai import OpenAI
                client = OpenAI(api_key=self.openai_api_key)
                messages = []
                if system_instruction:
                    messages.append({"role": "system", "content": system_instruction})
                messages.append({"role": "user", "content": prompt})
                
                resp = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=messages,
                    temperature=0.3
                )
                return resp.choices[0].message.content.strip()
            except Exception as e:
                logger.error(f"OpenAI call failed: {e}")

        return ""

    async def _call_llm(self, prompt: str, system_instruction: str = "") -> str:
        return await asyncio.to_thread(self._call_llm_sync, prompt, system_instruction)

    def _parse_json(self, raw_text: str):
        return parse_json_response(raw_text)

    async def summarize(self, full_text: str) -> SummaryResult:
        if not self.gemini_api_key and not self.openai_api_key:
            return SummaryResult(
                overview="Đây là bản tóm tắt mẫu: Đoạn ghi âm giới thiệu về hệ thống nhận dạng giọng nói thông minh, tự động dịch thuật và phân tích văn bản.",
                key_points=[
                    "Chuyển đổi âm thanh thành văn bản chính xác từng mốc thời gian.",
                    "Trợ lý AI tự động tóm tắt ý chính và giải thích thuật ngữ.",
                    "Hỗ trợ dịch thuật đa ngôn ngữ và hỏi đáp trực tiếp."
                ],
                action_items=[
                    "Cấu hình API Key trong file .env để kết nối AI thực tế.",
                    "Kiểm tra chức năng tải lên file audio thực tế."
                ]
            )

        prompt = f"""
Hãy phân tích và tóm tắt văn bản dưới đây thành định dạng JSON:
Nội dung văn bản:
\"\"\"{full_text}\"\"\"

Yêu cầu trả về đúng cấu trúc JSON:
{{
  "overview": "Đoạn tóm tắt ngắn gọn toàn bộ nội dung trong 2-3 câu",
  "key_points": ["Ý chính 1", "Ý chính 2", "Ý chính 3"],
  "action_items": ["Việc cần làm hoặc quyết định được đưa ra trong văn bản (nếu có)"]
}}
"""
        raw = await self._call_llm(prompt, "Bạn là chuyên gia phân tích và tóm tắt tài liệu âm thanh/cuộc họp.")
        try:
            data = self._parse_json(raw)
            return SummaryResult(
                overview=data.get("overview", ""),
                key_points=data.get("key_points", []),
                action_items=data.get("action_items", [])
            )
        except Exception as e:
            logger.error(f"Lỗi parse tóm tắt: {e}")
            return SummaryResult(overview=raw[:300], key_points=[], action_items=[])

    async def extract_keywords(self, full_text: str) -> KeywordsResult:
        if not self.gemini_api_key and not self.openai_api_key:
            return KeywordsResult(keywords=[
                KeywordItem(term="STT (Speech-to-Text)", definition="Công nghệ nhận diện và chuyển đổi giọng nói thành văn bản.", category="Công nghệ"),
                KeywordItem(term="Karaoke Sync", definition="Tính năng đồng bộ âm thanh với chữ chạy theo thời gian thực.", category="Tính năng"),
                KeywordItem(term="Diarization", definition="Nhận diện và phân biệt từng người nói khác nhau trong đoạn thu âm.", category="AI/ML")
            ])

        prompt = f"""
Hãy trích xuất 5-10 từ khóa, thuật ngữ chuyên ngành quan trọng nhất trong văn bản sau và giải thích ngắn gọn ý nghĩa của chúng.
Văn bản:
\"\"\"{full_text}\"\"\"

Trả về đúng cấu trúc JSON:
{{
  "keywords": [
    {{
      "term": "Tên từ khóa/thuật ngữ",
      "definition": "Định nghĩa hoặc giải thích dễ hiểu trong ngữ cảnh bài nói",
      "category": "Lĩnh vực (Công nghệ, Kinh tế, Giáo dục...)"
    }}
  ]
}}
"""
        raw = await self._call_llm(prompt, "Bạn là trợ lý ngôn ngữ chuyên phân tích và giải thích thuật ngữ chuyên môn.")
        try:
            data = self._parse_json(raw)
            items = [
                KeywordItem(
                    term=k.get("term", ""),
                    definition=k.get("definition", ""),
                    category=k.get("category", "Chung")
                ) for k in data.get("keywords", [])
            ]
            return KeywordsResult(keywords=items)
        except Exception as e:
            logger.error(f"Lỗi parse keywords: {e}")
            return KeywordsResult(keywords=[])

    async def translate(self, full_text: str, segments: List[TimestampSegment], target_language: str) -> TranslationResult:
        source_text = full_text.strip() if full_text else " ".join(s.text for s in segments).strip()
        lang_key = (target_language or "en").strip()
        lang_display = LANGUAGE_MAP.get(lang_key.lower(), lang_key)

        if not source_text and not segments:
            return TranslationResult(
                target_language=lang_key,
                translated_full_text="",
                translated_segments=[]
            )

        if not self.gemini_api_key and not self.openai_api_key:
            return TranslationResult(
                target_language=lang_key,
                translated_full_text=f"[{lang_key.upper()} Translation] " + source_text,
                translated_segments=[
                    TimestampSegment(
                        id=s.id,
                        start=s.start,
                        end=s.end,
                        text=f"[{lang_key.upper()}] " + s.text,
                        speaker=s.speaker
                    ) for s in segments
                ]
            )

        segments_data = [{"id": s.id, "text": s.text} for s in segments]
        prompt = f"""
Bạn phải dịch toàn bộ nội dung văn bản và từng phân đoạn bên dưới sang ngôn ngữ đích: {lang_display} (mã ngôn ngữ: {lang_key}).

QUY TẮC BẮT BUỘC:
1. Bắt buộc dịch 100% sang ngôn ngữ đích {lang_display}, KHÔNG ĐƯỢC giữ nguyên văn bản bằng ngôn ngữ gốc.
2. Giữ nguyên cấu trúc và số lượng phân đoạn, giữ đúng giá trị số nguyên "id" của từng phân đoạn.
3. Dịch tự nhiên, chuẩn xác theo ngữ cảnh bài nói/cuộc họp.

Văn bản gốc:
\"\"\"{source_text}\"\"\"

Danh sách phân đoạn cần dịch:
{json.dumps(segments_data, ensure_ascii=False)}

Trả về đúng JSON format:
{{
  "translated_full_text": "Toàn bộ văn bản đã dịch sang {lang_display}...",
  "translated_segments": [
    {{
      "id": 1,
      "text": "Câu đã dịch sang {lang_display}..."
    }}
  ]
}}
"""
        raw = await self._call_llm(
            prompt,
            f"Bạn là biên dịch viên đa ngôn ngữ chuyên nghiệp. Nhiệm vụ của bạn là luôn dịch chính xác và đầy đủ toàn bộ nội dung sang {lang_display}."
        )
        if not raw:
            raise RuntimeError(f"Không nhận được phản hồi dịch thuật từ AI cho ngôn ngữ {lang_display}.")

        try:
            data = self._parse_json(raw)
            seg_dict = {}
            for item in data.get("translated_segments", []):
                if "id" in item:
                    try:
                        seg_dict[int(item["id"])] = str(item.get("text", "")).strip()
                    except (ValueError, TypeError):
                        pass

            translated_segments = []
            for s in segments:
                translated_segments.append(
                    TimestampSegment(
                        id=s.id,
                        start=s.start,
                        end=s.end,
                        text=seg_dict.get(int(s.id), s.text) or s.text,
                        speaker=s.speaker
                    )
                )

            translated_full = (data.get("translated_full_text") or "").strip()
            if not translated_full and translated_segments:
                translated_full = " ".join(s.text for s in translated_segments)

            return TranslationResult(
                target_language=lang_key,
                translated_full_text=translated_full,
                translated_segments=translated_segments
            )
        except Exception as e:
            logger.error(f"Lỗi dịch thuật: {e}")
            return TranslationResult(
                target_language=lang_key,
                translated_full_text=raw,
                translated_segments=[]
            )

    async def chat(self, question: str, full_text: str, segments: List[TimestampSegment], history: List[ChatMessage]) -> ChatResponse:
        if not self.gemini_api_key and not self.openai_api_key:
            return ChatResponse(
                answer=f"Tôi đã nhận được câu hỏi '{question}'. Đây là câu trả lời mẫu dựa trên nội dung văn bản được ghi âm. Hãy gắn API Key để có câu trả lời phân tích thực tế.",
                citations=[
                    ChatCitation(
                        timestamp_start=segments[0].start if segments else 0.0,
                        timestamp_end=segments[0].end if segments else 5.0,
                        segment_text=segments[0].text if segments else full_text[:100]
                    )
                ]
            )

        seg_text = (
            "\n".join([f"[{s.start}s - {s.end}s] {s.speaker or 'Speaker'}: {s.text}" for s in segments[:100]])
            if segments
            else full_text
        )
        
        prompt = f"""
Dưới đây là nội dung một bài nói/cuộc họp đã được chuyển âm cùng mốc thời gian:
{seg_text}

Người dùng đặt câu hỏi: "{question}"

Yêu cầu:
1. Trả lời câu hỏi một cách rõ ràng, súc tích chỉ dựa trên thông tin có trong nội dung trên.
2. Trích dẫn mốc thời gian cụ thể (start, end) và đoạn trích chứng minh để người dùng có thể bấm nghe lại đúng giây đó.
3. Trả về đúng JSON format:
{{
  "answer": "Câu trả lời của bạn...",
  "citations": [
    {{
      "timestamp_start": 4.6,
      "timestamp_end": 11.2,
      "segment_text": "Đoạn trích chứng minh..."
    }}
  ]
}}
"""
        raw = await self._call_llm(prompt, "Bạn là trợ lý AI thông minh phân tích nội dung ghi âm cuộc họp/tài liệu âm thanh.")
        try:
            data = self._parse_json(raw)
            citations = [
                ChatCitation(
                    timestamp_start=float(c.get("timestamp_start", 0.0)),
                    timestamp_end=float(c.get("timestamp_end", 0.0)),
                    segment_text=c.get("segment_text", "")
                ) for c in data.get("citations", [])
            ]
            return ChatResponse(answer=data.get("answer", raw), citations=citations)
        except Exception as e:
            logger.error(f"Lỗi chat Q&A: {e}")
            return ChatResponse(answer=raw, citations=[])
