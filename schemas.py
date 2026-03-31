from pydantic import BaseModel,ConfigDict
from typing import List
from datetime import datetime
from typing import Optional



class DocumentCreate(BaseModel):
    title:str
    content:str
    source:str

class DocumentOut(BaseModel):
    id:int
    title:str
    content:str
    source:str

    model_config = ConfigDict(from_attributes=True)

class DocumentDetailOut(BaseModel):
    id:int
    title:str
    content:str
    source:str
    chunk_count:int
    created_at:datetime





class DocumentSummaryOut(BaseModel):
    id:int
    title:str
    source:str
    chunk_count:int
    created_at:datetime

class DocumentListOut(BaseModel):
    items:List[DocumentSummaryOut]

    model_config = ConfigDict(from_attributes=True)


class AskRequest(BaseModel):
    question:str

class CitationOut(BaseModel):
    document_id:int
    title:str
    source:str
    chunk_index:int
    text:str

    model_config = ConfigDict(from_attributes=True)


class AskOut(BaseModel):
    citations:List[CitationOut]
    answer:str
    status:str
    mode:str
    top_score: float
    threshold_used: float
    used_chunks: int


    model_config = ConfigDict(from_attributes=True)



class RetrievedChunkOut(BaseModel):
    chunk_id: int
    document_id: int
    title: str
    source: str
    chunk_index: int
    text: str




class QALogOut(BaseModel):
    id:int
    question:str
    answer:str
    status:str
    retrieved_chunk_ids:str
    resolved_chunk_count:int
    recorded_chunk_count:int
    created_at:datetime
    helpful:Optional[bool]=None
    top_score: float
    retrieved_chunks_snapshot: List[RetrievedChunkOut]



class QALogDetailOut(BaseModel):
    id: int
    question: str
    answer: str
    status: str
    mode: str
    retrieved_chunk_ids: str
    resolved_chunk_count:int
    recorded_chunk_count:int
    retrieved_chunks: List[RetrievedChunkOut]
    top_score: float
    helpful: Optional[bool] = None
    created_at: datetime
    


class QALogFeedbackUpdate(BaseModel):
    helpful:bool

class QALogFeedbackOut(BaseModel):
    id:int
    helpful:bool



class StatsOut(BaseModel):
    total_documents: int
    total_chunks: int
    total_logs: int
    grounded_count: int
    no_evidence_count: int
    error_count:int
    helpful_count: int
    unhelpful_count: int
    avg_top_score: float
    avg_grounded_top_score: float
    avg_no_evidence_top_score: float
    grounded_rate: float
    no_evidence_rate: float
    helpful_rate: float
    rejected_by_threshold_count:int
    rejected_by_generation_count:int
    grounded_answer_count:int
    generation_error_count:int

