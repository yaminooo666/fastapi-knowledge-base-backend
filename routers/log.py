import models, schemas
from sqlalchemy.orm import Session
from database import get_db
from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from sqlalchemy import func
import json

router=APIRouter(
    prefix="/logs",
    tags=["Logs"]
)

@router.get("/",response_model=List[schemas.QALogOut])
def get_logs(
    db:Session=Depends(get_db)
):
    logs=db.query(models.QALog).order_by(models.QALog.created_at.desc()).all()

    items=[]
    for log in logs:

        if not log.retrieved_chunk_ids:
            resolved_chunk_count=0
        else:
            resolved_chunk_count=len(log.retrieved_chunk_ids.split(","))

        
        if not log.retrieved_chunks_snapshot:
            snapshot = []
        else:
            snapshot = json.loads(log.retrieved_chunks_snapshot)

        items.append(
            {
                "id":log.id,
                "question":log.question,
                "answer":log.answer,
                "status":log.status,
                "retrieved_chunk_ids":log.retrieved_chunk_ids,
                "resolved_chunk_count":resolved_chunk_count,
                "recorded_chunk_count":len(snapshot),
                "created_at":log.created_at,
                "helpful":log.helpful,
                "top_score": log.top_score,
                "retrieved_chunks_snapshot": snapshot
            })

    return items





@router.get("/stats",response_model=schemas.StatsOut)
def get_stats(db:Session=Depends(get_db)):

    documents=db.query(models.Document).count()
    chunks=db.query(models.Chunk).count()
    logs=db.query(models.QALog).count()

    grounded_count=db.query(models.QALog).filter(models.QALog.status == "grounded").count()
    no_evidence_count=db.query(models.QALog).filter(models.QALog.status == "no_evidence").count()
    error_count=db.query(models.QALog).filter(models.QALog.status == "error").count()

    helpful_count=db.query(models.QALog).filter(models.QALog.helpful == True).count()
    unhelpful_count=db.query(models.QALog).filter(models.QALog.helpful == False).count()

    avg_top_score=db.query(func.avg(models.QALog.top_score)).scalar() or 0.0
    avg_grounded_top_score=(db.query(func.avg(models.QALog.top_score))
                        .filter(models.QALog.status == "grounded")
                        .scalar() or 0.0)
    avg_no_evidence_top_score=(db.query(func.avg(models.QALog.top_score))
                            .filter(models.QALog.status == "no_evidence")
                            .scalar() or 0.0)#scalar把查询结果变成一个单独值

    if logs==0:
        grounded_rate=0.0
        no_evidence_rate=0.0
        helpful_rate=0.0
    else:
        grounded_rate=grounded_count/logs
        no_evidence_rate=no_evidence_count/logs
        helpful_rate=helpful_count/logs


    rejected_by_threshold_count=db.query(models.QALog).filter(models.QALog.mode=="rejected_by_threshold").count()
    rejected_by_generation_count=db.query(models.QALog).filter(models.QALog.mode=="rejected_by_generation").count()
    grounded_answer_count=db.query(models.QALog).filter(models.QALog.mode=="grounded_answer").count()
    generation_error_count=db.query(models.QALog).filter(models.QALog.mode=="generation_error").count()

    return {
        "total_documents": documents,
        "total_chunks": chunks,
        "total_logs": logs,
        "grounded_count": grounded_count,
        "no_evidence_count": no_evidence_count,
        "error_count":error_count,
        "helpful_count": helpful_count,
        "unhelpful_count": unhelpful_count,
        "avg_top_score": round(float(avg_top_score),4),#小数点后四位
        "avg_grounded_top_score": round(float(avg_grounded_top_score),4),
        "avg_no_evidence_top_score":round(float(avg_no_evidence_top_score),4),
        "grounded_rate": round(float(grounded_rate),4),
        "no_evidence_rate": round(float(no_evidence_rate),4),
        "helpful_rate": round(float(helpful_rate),4),
        "rejected_by_threshold_count":rejected_by_threshold_count,
        "rejected_by_generation_count":rejected_by_generation_count,
        "grounded_answer_count":grounded_answer_count,
        "generation_error_count":generation_error_count

    }




@router.get("/{log_id}", response_model=schemas.QALogDetailOut)
def get_log_detail(
    log_id:int,
    db:Session=Depends(get_db)
):
    log=db.query(models.QALog).filter(models.QALog.id==log_id).first()
    if log is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="log not exist" )

    if not log.retrieved_chunk_ids:
        chunk_ids=[]
    else:
        chunk_ids=[int(x) for x in log.retrieved_chunk_ids.split(",")]

    
    
    if not log.retrieved_chunks_snapshot:
        snapshot = []
    else:
        snapshot = json.loads(log.retrieved_chunks_snapshot)



    return {
        "id":log.id,
        "question": log.question,
        "answer": log.answer,
        "status": log.status,
        "mode":log.mode,
        "retrieved_chunk_ids": log.retrieved_chunk_ids,
        "created_at": log.created_at,
        "helpful": log.helpful,
        "top_score": log.top_score,
        "resolved_chunk_count":len(snapshot),
        "recorded_chunk_count":len(chunk_ids),
        "retrieved_chunks":snapshot
    }



@router.patch("/{log_id}/feedback",response_model=schemas.QALogFeedbackOut)
def update_feedback(
    feedback:schemas.QALogFeedbackUpdate,
    log_id:int,
    db:Session=Depends(get_db)
):
    log=db.query(models.QALog).filter(models.QALog.id==log_id).first()
    if log is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="log not exist" )

    log.helpful=feedback.helpful

    db.commit()
    db.refresh(log)

    return {
        "id":log_id,
        "helpful":log.helpful
    }

