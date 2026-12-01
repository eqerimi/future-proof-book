import os
import time
from collections import defaultdict
import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="Living Book Gemini Proxy")
ALLOWED_ORIGINS = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:4321").split(",") if o.strip()]
app.add_middleware(CORSMiddleware, allow_origins=ALLOWED_ORIGINS, allow_methods=["POST", "OPTIONS"], allow_headers=["Content-Type"])

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_ID = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
GEMINI_ENDPOINT = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL_ID}:generateContent"
RATE_LIMIT = int(os.getenv("RATE_LIMIT_PER_MIN", "15"))
request_log: dict[str, list[float]] = defaultdict(list)

class ProxyPayload(BaseModel):
    systemInstruction: dict | None = None
    contents: list[dict]
    generationConfig: dict | None = None

@app.get("/health")
async def health():
    return {"status": "ok", "model": MODEL_ID}

@app.post("/synthesize")
async def synthesize(payload: ProxyPayload, request: Request):
    if not GEMINI_API_KEY:
        raise HTTPException(status_code=500, detail="Missing GEMINI_API_KEY.")
    ip = request.headers.get("x-forwarded-for", "").split(",")[0].strip() or (request.client.host if request.client else "unknown")
    now = time.time()
    recent = [t for t in request_log[ip] if t > now - 60.0]
    if len(recent) >= RATE_LIMIT:
        raise HTTPException(status_code=429, detail="Rate limit exceeded.")
    recent.append(now)
    request_log[ip] = recent
    if len(str(payload.contents)) > 15000:
        raise HTTPException(status_code=413, detail="Payload too large.")
    body = {"contents": payload.contents, "generationConfig": {"temperature": 0.2, "maxOutputTokens": 512}}
    if payload.systemInstruction:
        body["systemInstruction"] = payload.systemInstruction
    async with httpx.AsyncClient(timeout=25.0) as client:
        resp = await client.post(GEMINI_ENDPOINT, params={"key": GEMINI_API_KEY}, json=body)
    if resp.status_code != 200:
        raise HTTPException(status_code=resp.status_code, detail="Upstream Gemini API error.")
    return resp.json()
