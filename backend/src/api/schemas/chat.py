from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

from src.domain.retrieval_plan import QueryMode


class ChatQueryRequest(BaseModel):
    query: str = Field(..., max_length=4000, description="Câu hỏi từ người dùng")
    project_id: str = Field(..., description="ID của repository cần truy vấn")
    top_k: int = Field(default=5, description="Số lượng context tối đa")
    session_id: Optional[str] = Field(default=None, description="Chat Session ID")
    mode: QueryMode = Field(
        default=QueryMode.FAST, description="Query mode: fast or thinking"
    )


class SearchResultSchema(BaseModel):
    code_text: str
    file_path: str
    start_line: int
    end_line: int
    node_id: str
    score: float
    metadata: Optional[Dict[str, Any]] = None


class ChatQueryResponse(BaseModel):
    query: str
    context: List[SearchResultSchema]


class ChatAnswerResponse(BaseModel):
    query: str
    answer: str
    context: List[SearchResultSchema]
    session_id: Optional[str] = None
    session_title: Optional[str] = None


class ChatCallersRequest(BaseModel):
    node_id: str = Field(..., description="ID của hàm/node cần tìm callers")
    project_id: str = Field(..., description="ID của repository")


class CallerInfo(BaseModel):
    node_id: str
    name: str
    file_path: str
    start_line: int
    end_line: int
    type: str


class ChatCallersResponse(BaseModel):
    target_node_id: str
    callers: List[CallerInfo]


class ChatSimilarRequest(BaseModel):
    node_id: str = Field(..., description="ID của node mẫu")
    project_id: str = Field(..., description="ID của repository")
    limit: int = Field(default=5, description="Số lượng kết quả tương tự")


class ChatSimilarResponse(BaseModel):
    target_node_id: str
    similar_code: List[SearchResultSchema]


class ChatCompareRequest(BaseModel):
    source_a: str = Field(..., description="Tên file, module, hoặc query cho source A")
    source_b: str = Field(..., description="Tên file, module, hoặc query cho source B")
    project_id: str = Field(..., description="ID của repository")
    query: str = Field(
        default=None, description="Câu hỏi bổ sung về so sánh (optional)"
    )


class ChatCompareResponse(BaseModel):
    source_a_path: str
    source_b_path: str
    comparison: str
    context_a: List[SearchResultSchema]
    context_b: List[SearchResultSchema]


class ChatFeedbackRequest(BaseModel):
    repo_id: str = Field(..., description="ID của repository")
    query: str = Field(..., description="Câu hỏi của user")
    answer: str = Field(..., description="Câu trả lời của AI")
    feedback: str = Field(..., description="Loại feedback: upvote | downvote")
    comment: Optional[str] = Field(
        default=None, description="Bình luận bổ sung (optional)"
    )
    message_id: Optional[str] = Field(default=None, description="ID của chat message")
    session_id: Optional[str] = Field(default=None, description="ID của chat session")
    correction: Optional[str] = Field(
        default=None, description="User-submitted correct answer (optional)"
    )


class ChatFeedbackResponse(BaseModel):
    id: str
    feedback: str
    correction_generated: bool = False
