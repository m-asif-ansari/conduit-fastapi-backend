from fastapi import FastAPI
from app.api.routes import articles

app = FastAPI()

app.include_router(articles.router, prefix="/api/articles", tags=["articles"])

@app.get("/")
async def root():
    return {"message": "Welcome to Conduit FastAPI!"}

@app.get("/health")
async def health_check():
    return {"status": "ok"}

