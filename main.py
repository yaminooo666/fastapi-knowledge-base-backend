from fastapi import FastAPI
from database import engine,Base
from routers import documents,ask,log


Base.metadata.create_all(bind=engine)

app = FastAPI()
app.include_router(documents.router)
app.include_router(ask.router)
app.include_router(log.router)



