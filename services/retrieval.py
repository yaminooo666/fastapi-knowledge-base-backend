from math import sqrt
import json
from google.genai import types
import models, schemas
from google import genai
from fastapi import HTTPException, status
from config import settings



client = genai.Client(api_key=settings.gemini_api_key)
def split_text(text:str):
    text=text.strip()
    chunks=[]
    chunk_size = settings.chunk_size
    overlap = settings.chunk_overlap
    step=chunk_size-overlap

    if step <= 0:
        raise ValueError("chunk_overlap must be smaller than chunk_size")

    for i in range(0,len(text),step):#step控制的是起点往后移动多少，即i
        chunk=text[i:i+chunk_size]
        if chunk:
            chunks.append(chunk)

        if i+chunk_size>=len(text):
            break
        
    return chunks


def serialize_embedding(embedding):
    embedding_text=json.dumps(embedding)
    return embedding_text

def deserialize_embedding(embedding_text):
    embedding=json.loads(embedding_text)
    return embedding


def get_embedding(text:str):
    
    text=text.strip()

    result=client.models.embed_content(
        model="gemini-embedding-001",
        contents=text,
        config=types.EmbedContentConfig(task_type="SEMANTIC_SIMILARITY")
    )
    return result.embeddings[0].values


def cosine_similarity(a, b):
    dot_product=sum(x * y for x, y in zip(a, b))

    sum_a=sum(x**2 for x in a)
    norm_a=sqrt(sum_a)

    sum_b=sum(x**2 for x in b)
    norm_b=sqrt(sum_b)

    if norm_a==0 or norm_b==0:
        return 0

    return dot_product/(norm_a*norm_b)


def retrieve_top_chunks(question, db ,k=3):
    chunks=db.query(models.Chunk).all()
    question=question.strip()

    if not chunks:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="knowledge base is empty" )

    qa_embedding=get_embedding(question)

    scored_chunks=[]
    
   
    for chunk in chunks:
        chunk_embedding_text=chunk.embedding_text
        chunk_embedding=deserialize_embedding(chunk_embedding_text)

        score=cosine_similarity(qa_embedding,chunk_embedding)
        
        scored_chunks.append({
            "score": score,
            "chunk": chunk
        })

    ranked_chunks=sorted(
        scored_chunks,
        key=lambda item: item["score"],#lambda = 用一行快速写一个很小的函数 /lambda 参数: 返回值/代表按score排序
        reverse=True
    )


    return ranked_chunks[:k]



def save_document_with_chunks(title,content,source,db):

    if not title.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="title cannot be empty" )

    if not content.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="content cannot be empty" )

    if not source.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="source cannot be empty" )


    try:
        new_document=models.Document(
            title=title.strip(),
            content=content.strip(),
            source=source.strip())

        db.add(new_document)
        db.flush()

        chunks=split_text(new_document.content)


        for i,row in enumerate(chunks,start=1):
            embedding=get_embedding(row)
            
            embedding_text=serialize_embedding(embedding)

            chunk=models.Chunk(content=row,document_id=new_document.id,chunk_index=i,embedding_text=embedding_text)
            
            db.add(chunk)

        db.commit()
        db.refresh(new_document)
        return new_document

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"failed to create document: {str(e)}"
        )

  