from database import Base
from sqlalchemy import Column, Integer, String,ForeignKey,DateTime,Boolean,Text,Float
from datetime import datetime


class Document(Base):
    __tablename__ = "documents"
    id= Column(Integer, primary_key=True, index=True)
    content= Column(Text)
    title= Column(String)
    source= Column(String)

    created_at= Column(DateTime,default=datetime.utcnow)


class Chunk(Base):
    __tablename__ = "chunks"
    id= Column(Integer, primary_key=True, index=True)
    chunk_index=Column(Integer)
    content= Column(Text)
    document_id=Column(Integer,ForeignKey("documents.id"))
    embedding_text=Column(Text)

    created_at= Column(DateTime,default=datetime.utcnow)


class QALog(Base):
    __tablename__ = "logs"
    id= Column(Integer, primary_key=True, index=True)
    question= Column(Text)
    answer= Column(Text)
    status= Column(String)
    mode = Column(String)
    retrieved_chunk_ids= Column(String)
    created_at= Column(DateTime,default=datetime.utcnow)
    helpful=Column(Boolean,default=None)
    top_score=Column(Float,nullable=False)
    retrieved_chunks_snapshot = Column(Text)
    


