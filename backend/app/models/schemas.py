from typing import List, Optional
from pydantic import BaseModel, Field


class TimestampSegment(BaseModel):
    id: int
    start: float = Field(..., description="Thời điểm bắt đầu (giây)")
    end: float = Field(..., description="Thời điểm kết thúc (giây)")
    text: str = Field(..., description="Văn bản tại mốc thời gian")
    speaker: Optional[str] = Field(default=None, description="Tên hoặc nhãn người nói (nếu có)")


class TranscriptionResult(BaseModel):
    file_id: str
    filename: str
    duration_seconds: Optional[float] = None
    language: Optional[str] = "vi"
    full_text: str
    segments: List[TimestampSegment] = []


class SummaryResult(BaseModel):
    overview: str = Field(..., description="Tóm tắt ngắn gọn tổng thể bài nói")
    key_points: List[str] = Field(default=[], description="Các ý chính rút ra")
    action_items: List[str] = Field(default=[], description="Các việc cần làm / quyết định quan trọng")


class KeywordItem(BaseModel):
    term: str = Field(..., description="Từ khóa hoặc thuật ngữ chuyên môn")
    definition: str = Field(..., description="Giải thích ngắn gọn ý nghĩa trong ngữ cảnh")
    category: Optional[str] = Field(default="Chung", description="Phân loại (Công nghệ, Kinh doanh, Y khoa...)")


class KeywordsResult(BaseModel):
    keywords: List[KeywordItem] = []


class TranslationResult(BaseModel):
    target_language: str
    translated_full_text: str
    translated_segments: List[TimestampSegment] = []


class ChatCitation(BaseModel):
    timestamp_start: float
    timestamp_end: float
    segment_text: str


class ChatMessage(BaseModel):
    role: str = Field(..., description="user hoặc assistant")
    content: str


class ChatRequest(BaseModel):
    question: str
    full_text: str
    segments: List[TimestampSegment] = []
    history: List[ChatMessage] = []


class ChatResponse(BaseModel):
    answer: str
    citations: List[ChatCitation] = []


class ProcessAllResponse(BaseModel):
    transcription: TranscriptionResult
    summary: SummaryResult
    keywords: KeywordsResult
    translation: Optional[TranslationResult] = None
