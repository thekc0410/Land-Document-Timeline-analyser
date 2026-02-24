"""
api.py — FastAPI backend for the Karnataka Land Document Analyzer.
Serves endpoints consumed by frontend.py.
Run: uvicorn api:app --host 0.0.0.0 --port 8000
"""

import re
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import uvicorn

from ocr import extract_text
from rag import ask as rag_ask, analyze_document

app = FastAPI(title="Land Document Analyzer API", version="1.0.0")

# Allow Streamlit frontend (localhost) to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Models ────────────────────────────────────────────────────────────────────

class QueryRequest(BaseModel):
    query: str


class QueryResponse(BaseModel):
    answer: str
    records: List[str]
    records_count: int


# ── Helpers ───────────────────────────────────────────────────────────────────

def _parse_analysis(raw: str) -> dict:
    """
    Best-effort parser to pull structured fields out of the LLM's free-text
    analysis so frontend.py can display cards for risk, confidence, etc.
    Falls back gracefully if fields are not found.
    """
    def _find(pattern, text, default=""):
        m = re.search(pattern, text, re.IGNORECASE)
        return m.group(1).strip() if m else default

    risk = _find(r"risk level[^\n:]*:\s*\**([A-Za-z]+)\**", raw) or \
           _find(r"\b(Critical|High|Medium|Low)\b", raw)

    confidence_str = _find(r"confidence score[^\n:]*:\s*(\d+)", raw)
    confidence = int(confidence_str) if confidence_str.isdigit() else 0

    recommendation = _find(r"recommended action[^\n:]*:\s*(.+)", raw) or \
                     _find(r"recommendation[^\n:]*:\s*(.+)", raw)

    summary = _find(r"document summary[^\n:]*:\s*(.+?)(?=\n\n|\n#|\Z)", raw)
    if not summary:
        # Take first 300 chars as a fallback summary
        summary = raw[:300].strip()

    # Parse issues sections (simple heuristic)
    hard_flags, soft_warnings, minor = [], [], []
    for line in raw.splitlines():
        ll = line.lower()
        if any(kw in ll for kw in ["hard red flag", "red flag"]):
            clean = re.sub(r"^[\*\-\d\.\s]+", "", line).strip()
            if clean:
                hard_flags.append(clean)
        elif any(kw in ll for kw in ["soft warning", "warning"]):
            clean = re.sub(r"^[\*\-\d\.\s]+", "", line).strip()
            if clean:
                soft_warnings.append(clean)
        elif any(kw in ll for kw in ["minor discrepancy", "minor"]):
            clean = re.sub(r"^[\*\-\d\.\s]+", "", line).strip()
            if clean:
                minor.append(clean)

    return {
        "risk_level": risk if risk else "Unknown",
        "confidence_score": confidence,
        "recommendation": recommendation if recommendation else "Consult Lawyer",
        "summary": summary,
        "raw_analysis": raw,
        "issues": {
            "hard_red_flags": hard_flags,
            "soft_warnings": soft_warnings,
            "minor_discrepancies": minor,
        },
    }


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "ok", "service": "Land Document Analyzer API"}


@app.post("/api/analyze")
async def analyze(
    documents: List[UploadFile] = File(...),
    state: str = Form(default="Karnataka"),
):
    """
    Accept one or more uploaded documents, run OCR, then analyze with LLaMA.
    """
    if not documents:
        raise HTTPException(status_code=400, detail="No documents uploaded.")

    doc_texts = {}
    for upload in documents:
        file_bytes = await upload.read()
        try:
            text = extract_text(file_bytes, upload.filename)
            doc_texts[upload.filename] = text if text else f"[No text extracted from {upload.filename}]"
        except Exception as e:
            doc_texts[upload.filename] = f"[OCR Error: {e}]"

    try:
        raw_analysis, similar_records = analyze_document(doc_texts, state)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {e}")

    result = _parse_analysis(raw_analysis)
    result["similar_records"] = similar_records
    return result


@app.post("/api/query", response_model=QueryResponse)
def query_dataset(req: QueryRequest):
    """Free-text question answered using the ChromaDB dataset + LLaMA."""
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty.")
    try:
        answer, chunks = rag_ask(req.query)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    return QueryResponse(answer=answer, records=chunks, records_count=len(chunks))


# ── Dev runner ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)


@app.post("/api/timeline")
async def timeline_endpoint(
    documents: List[UploadFile] = File(...),
):
    """Extract ownership mutation timeline from uploaded documents."""
    if not documents:
        raise HTTPException(status_code=400, detail="No documents uploaded.")

    from ocr import extract_text
    from rag import extract_timeline

    doc_texts = {}
    for upload in documents:
        file_bytes = await upload.read()
        try:
            text = extract_text(file_bytes, upload.filename)
            doc_texts[upload.filename] = text if text else f"[No text extracted from {upload.filename}]"
        except Exception as e:
            doc_texts[upload.filename] = f"[OCR Error: {e}]"

    try:
        timeline = extract_timeline(doc_texts)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Timeline extraction failed: {e}")

    return {"timeline": timeline}