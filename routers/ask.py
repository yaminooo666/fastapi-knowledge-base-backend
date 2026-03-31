import models, schemas
from sqlalchemy.orm import Session
from database import get_db
from google import genai
from config import settings
from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from fastapi import APIRouter
from services.retrieval import (
    serialize_embedding,
    deserialize_embedding,
    get_embedding,
    retrieve_top_chunks,
)
import json




router = APIRouter(
    prefix="/ask",      
    tags=["Ask"]        
)

client = genai.Client(api_key=settings.gemini_api_key)
def generate_answer(question:str,context:str):

    if not context.strip():
        return {
            "answer":"未找到足够依据",
            "status": "no_evidence",
            "mode": "rejected_by_empty_context"
        }

    prompt=f"""请根据给定参考，回答用户的问题。回答必须简洁、准确，只根据参考里的内容，不要编造、扩展或加入评价。
                如果参考中没有足够依据，请明确回答：未找到足够依据。

        问题：{question}
        参考：{context}"""

    try:
        response=client.models.generate_content(
            model="gemini-3-flash-preview",
            contents=prompt
        )
        answer=response.text.strip()

        if "未找到足够依据" in answer:
                return {
                    "answer": answer,
                    "status": "no_evidence",
                    "mode": "rejected_by_generation"
                }

        return {
            "answer": answer,
            "status": "grounded",
            "mode": "grounded_answer"
        }

    except Exception:
        return {
            "answer": "sorry we cannot find answer",
            "status": "error",
            "mode": "generation_error"
        }




@router.post("/", response_model=schemas.AskOut)
def ask_question(
    request: schemas.AskRequest,
    db: Session = Depends(get_db)
):
    question = request.question.strip()
    if not question:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="question cannot be empty"
        )

    top_chunks = retrieve_top_chunks(question, db, k=3)
    top_score = top_chunks[0]["score"]

    if top_score < settings.retrieval_score_threshold:
        result = {
            "answer": "未找到足够依据",
            "status": "no_evidence",
            "mode": "rejected_by_threshold"
        }
    else:
        context = "\n\n".join(item["chunk"].content for item in top_chunks)
        result = generate_answer(question, context)

    citations = []
    retrieved_chunks_snapshot_data = []

    for item in top_chunks:
        chunk = item["chunk"]
        document = db.query(models.Document).filter(models.Document.id == chunk.document_id).first()

        if document is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="document not exist")

        chunk_data = {
            "chunk_id": chunk.id,
            "document_id": document.id,
            "title": document.title,
            "source": document.source,
            "chunk_index": chunk.chunk_index,
            "text": chunk.content
        }

        retrieved_chunks_snapshot_data.append(chunk_data)

        if result["status"] == "grounded":
            citations.append({
                "title": document.title,
                "document_id": document.id,
                "source": document.source,
                "chunk_index": chunk.chunk_index,
                "text": chunk.content
            })
  
    retrieved_chunks_snapshot = json.dumps(retrieved_chunks_snapshot_data,ensure_ascii=False)


    retrieved_chunk_ids = ",".join(str(item["chunk"].id) for item in top_chunks)

    log = models.QALog(
        question=question,
        answer=result["answer"],
        status=result["status"],
        mode=result["mode"],
        retrieved_chunk_ids=retrieved_chunk_ids,
        top_score=top_score,
        retrieved_chunks_snapshot=retrieved_chunks_snapshot
    )

    db.add(log)
    db.commit()
    db.refresh(log)

    return {
        "answer": result["answer"],
        "status": result["status"],
        "mode": result["mode"],
        "top_score": top_score,
        "threshold_used": settings.retrieval_score_threshold,
        "used_chunks": len(top_chunks),
        "citations": citations
    }