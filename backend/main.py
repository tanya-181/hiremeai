import json
import os
import time
from collections import defaultdict
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse
from groq import Groq
from pydantic import BaseModel
from pypdf import PdfReader

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL = "openai/gpt-oss-120b"

BASE = Path(__file__).parent
RESUME_PDF = BASE / os.getenv("RESUME_FILE", "TANYA_KUMARI_RESUME.pdf")
CACHE = BASE / "parsed_resume.json"

app = FastAPI(title="Resume AI Assistant")


class Experience(BaseModel):
    company: str | None = None
    role: str | None = None
    duration: str | None = None
    description: str | None = None
    skills_used: list[str] = []


class Resume(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    total_experience_years: float | None = None
    skills: list[str] = []
    experiences: list[Experience] = []
    education: list[str] = []
    projects: list[str] = []
    certifications: list[str] = []


class Message(BaseModel):
    role: str  # "user" or "assistant"
    content: str


class ChatRequest(BaseModel):
    question: str
    history: list[Message] = []


def read_pdf(path: Path) -> str:
    reader = PdfReader(path)
    return "\n".join(p.extract_text() or "" for p in reader.pages)


def parse_resume(text: str) -> Resume:
    system_prompt = f"""
You are an expert resume parser. Extract information based on meaning,
not only exact headings (Experience, Work History, Internships, etc. may all
hold experience). Skills may appear anywhere in the resume.

Return ONLY valid JSON matching this schema:
{Resume.model_json_schema()}

Rules:
1. Do not invent information.
2. If a value is not available, return null.
3. If a list has no information, return an empty list.
4. Include internships inside experiences.
5. Extract skills mentioned across the entire resume.
"""
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Parse the following resume:\n\n{text}"},
        ],
        response_format={"type": "json_object"},
    )
    return Resume(**json.loads(response.choices[0].message.content))


_resume: Resume | None = None


def get_resume() -> Resume:
    """Parse the PDF once and cache it (memory + disk) instead of on every request."""
    global _resume
    if _resume:
        return _resume
    try:
        if CACHE.exists() and CACHE.stat().st_mtime > RESUME_PDF.stat().st_mtime:
            _resume = Resume(**json.loads(CACHE.read_text()))
            return _resume
    except Exception:
        pass  # broken cache, parse again below
    _resume = parse_resume(read_pdf(RESUME_PDF))
    CACHE.write_text(_resume.model_dump_json(indent=2))
    return _resume


def ask_candidate(question: str, history: list[Message], resume: Resume, stream: bool = False):
    system_prompt = f"""
You are an AI assistant representing a job candidate, speaking with recruiters
and hiring managers. Everything you know about the candidate:

{resume.model_dump_json(indent=2)}

Rules:
1. Answer only using this information. Never invent facts.
2. If information is unavailable, say: "I don't have enough information to answer that."
3. Be professional, warm and concise (under 120 words unless asked for detail).
4. Refer to the candidate by first name. Use short paragraphs or simple dashes for lists.
5. Politely decline questions unrelated to the candidate's professional profile.
6. Use plain text only. Never use markdown symbols such as ** or #. For lists, put each item on a new line starting with a dash.
"""
    messages = [{"role": "system", "content": system_prompt}]
    messages += [m.model_dump() for m in history[-8:] if m.role in ("user", "assistant")]
    messages.append({"role": "user", "content": question})
    if stream:
        return client.chat.completions.create(model=MODEL, messages=messages, temperature=0.2, stream=True)
    response = client.chat.completions.create(model=MODEL, messages=messages, temperature=0.2)
    return response.choices[0].message.content


@app.get("/")
def home():
    return FileResponse(BASE.parent / "frontend" / "index.html")


@app.get("/resume.pdf")
def download_resume():
    return FileResponse(RESUME_PDF, filename=RESUME_PDF.name)


# Simple per-IP rate limit so strangers can't drain your Groq quota
HITS: dict[str, list[float]] = defaultdict(list)


def limit(http: Request, max_calls: int = 20, window: int = 600):
    ip = http.client.host if http.client else "?"
    now = time.time()
    HITS[ip] = [t for t in HITS[ip] if now - t < window]
    if len(HITS[ip]) >= max_calls:
        raise HTTPException(429, "Too many questions. Please try again in a few minutes.")
    HITS[ip].append(now)


@app.get("/api/profile")
def profile():
    try:
        data = get_resume().model_dump()
    except Exception as e:
        raise HTTPException(500, f"Could not load resume: {e}")
    data["links"] = {k: v for k, v in {
        "LinkedIn": os.getenv("LINKEDIN_URL"),
        "GitHub": os.getenv("GITHUB_URL"),
        "Portfolio": os.getenv("PORTFOLIO_URL"),
    }.items() if v}
    return data


@app.post("/api/chat")
def chat(request: ChatRequest, http: Request):
    limit(http)
    question = request.question.strip()
    if not question:
        raise HTTPException(400, "Question is empty.")
    try:
        return {"answer": ask_candidate(question[:1000], request.history, get_resume())}
    except Exception as e:
        raise HTTPException(500, f"The assistant is unavailable right now: {e}")


@app.post("/api/chat/stream")
def chat_stream(request: ChatRequest, http: Request):
    limit(http)
    question = request.question.strip()
    if not question:
        raise HTTPException(400, "Question is empty.")
    resume = get_resume()

    def gen():
        try:
            for chunk in ask_candidate(question[:1000], request.history, resume, stream=True):
                yield chunk.choices[0].delta.content or ""
        except Exception:
            yield "\n[The assistant is unavailable right now.]"

    return StreamingResponse(gen(), media_type="text/plain")
