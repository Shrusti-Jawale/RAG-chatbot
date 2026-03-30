import os, shutil
from fastapi import FastAPI, UploadFile, File, Query
from fastapi.middleware.cors import CORSMiddleware
from rag_pipeline import process_pdf, ask_question
from chat_history import get_history

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    path = os.path.join("uploads", file.filename)
    os.makedirs("uploads", exist_ok=True)
    with open(path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    process_pdf(path)
    return {"message": "File processed"}

@app.post("/ask")
async def ask(
    query: str = Query(...),
    selected_docs: list[str] = Query(None),
    session_id: str = Query("default")   
):
    return {
        "answer": ask_question(query, selected_docs, session_id)
    }

@app.get("/history")
def history(session_id: str = "default"):
    return get_history(session_id)