import models, schemas
from sqlalchemy.orm import Session
from database import get_db
import json
from google.genai import types
from fastapi import APIRouter, Depends, HTTPException, status,UploadFile, File, Form
import os
from services.retrieval import (
    split_text,
    serialize_embedding,
    deserialize_embedding,
    get_embedding,
    cosine_similarity,
    retrieve_top_chunks,
    save_document_with_chunks
)



router = APIRouter(
    prefix="/documents",      
    tags=["Documents"]        
)


@router.post("/", response_model=schemas.DocumentOut)
def create_document(
    document:schemas.DocumentCreate,
    db:Session=Depends(get_db)):

    new_document=save_document_with_chunks(document.title,document.content,document.source,db)
    return new_document
  


@router.post("/upload",response_model=schemas.DocumentOut)
async def upload_documents(
    file:UploadFile=File(...),
    source:str=Form(...),
    title:str | None = Form(None),
    db:Session=Depends(get_db)
):
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="file name missing"
        )

    ext=os.path.splitext(file.filename)[1].lower()
    if ext not in[".txt",".md"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="only .txt and .md files are supported"
        )

    try:
        content_bytes = await file.read()
        content = content_bytes.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="file must be utf-8 encoded text"
        )
        

    if not title or not title.strip():
        final_title=os.path.splitext(file.filename)[0]
    else:
        final_title=title.strip()

    get_file_document=save_document_with_chunks(final_title,content,source,db)
    return get_file_document
    


@router.get("/",response_model=schemas.DocumentListOut)
def get_documents(
    db:Session=Depends(get_db)
):

    documents=db.query(models.Document).all()

    items=[
    {
        "id":doc.id,
        "title":doc.title.strip(),
        "source":doc.source.strip(),
        "chunk_count":db.query(models.Chunk).filter(models.Chunk.document_id==doc.id).count(),
        "created_at":doc.created_at
    }
    for doc in documents
   ]

    return {"items":items}


@router.get("/{document_id}",response_model=schemas.DocumentDetailOut)
def get_document(
    document_id:int,
    db:Session=Depends(get_db)
):
    document=db.query(models.Document).filter(models.Document.id==document_id).first()

    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="document not exist" )

    chunk_count = db.query(models.Chunk).filter(models.Chunk.document_id == document_id).count()

    return {
        "id": document.id,
        "title": document.title,
        "content": document.content,
        "source": document.source,
        "created_at": document.created_at,
        "chunk_count": chunk_count
    }


@router.delete("/{document_id}")
def delete_document(
    document_id:int,
    db:Session=Depends(get_db)
):
    document=db.query(models.Document).filter(models.Document.id==document_id).first()

    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="document not exist" )

    chunks=db.query(models.Chunk).filter(models.Chunk.document_id==document_id).all()

    for chunk in chunks:
        db.delete(chunk)

    db.delete(document)
    db.commit()

    return {"message":f"ID {document_id} deleted successfully"}