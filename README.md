# HireMeAI: an AI assistant that answers questions about my resume

**Live demo: https://hiremeai-wi5b.onrender.com**

A personal portfolio with a built-in AI assistant. Recruiters and hiring managers can read my profile, or simply ask questions like "Tell me about your RAG project" and get answers grounded in my resume.

The first visit can take up to a minute while the free hosting plan wakes up.

## Features

- **Resume parsing with an LLM.** The PDF is converted into structured JSON (skills, experience, projects, education) using a schema-constrained prompt.
- **Grounded chat assistant.** Answers come only from the parsed resume. If the information isn't there, it says so instead of guessing.
- **Streaming replies** that appear word by word.
- **Conversation memory.** The last few messages are sent with each question, so follow-ups work.
- **Portfolio page.** Hero section, project cards with GitHub links, grouped skills, experience timeline, light and dark mode, and a mobile-friendly layout.
- **Parse once, then cache.** The resume is parsed on first use and cached, so visitors don't trigger repeated LLM calls.
- **Rate limiting** per visitor to protect the API quota.

## Tech stack

| Area | Tools |
|---|---|
| Backend | Python, FastAPI, Pydantic |
| LLM | Groq (`openai/gpt-oss-120b`) |
| PDF reading | pypdf |
| Frontend | HTML, CSS and vanilla JavaScript (single file) |
| Hosting | Render |

## How it works

1. `pypdf` extracts the text from the resume PDF.
2. The text goes to the LLM with a Pydantic JSON schema, and the result is saved as `parsed_resume.json`.
3. `/api/profile` feeds the portfolio page from that data.
4. `/api/chat/stream` sends the parsed resume, recent messages and the new question to the LLM, with rules to answer only from the resume, and streams the reply back.

## Project structure

```
hiremeai/
├── backend/
│   ├── main.py                  # FastAPI app and API routes
│   └── TANYA_KUMARI_RESUME.pdf  # resume used by the assistant
├── frontend/
│   └── index.html               # portfolio page and chat UI
├── requirements.txt
└── pyproject.toml
```

## Run it locally

1. Clone the repo and install dependencies:
   ```
   pip install -r requirements.txt
   ```
2. Create a `.env` file in the project folder:
   ```
   GROQ_API_KEY=your_key_here
   LINKEDIN_URL=https://linkedin.com/in/your-profile   # optional
   GITHUB_URL=https://github.com/your-username         # optional
   PORTFOLIO_URL=https://your-site.com                 # optional
   ```
3. Start the server:
   ```
   uvicorn main:app --app-dir backend --reload
   ```
4. Open http://127.0.0.1:8000.

To use your own resume, replace the PDF in `backend/` and set `RESUME_FILE` to its file name. Delete `parsed_resume.json` if it exists so the new resume is parsed.

## Deploy on Render

- **Build command:** `pip install -r requirements.txt`
- **Start command:** `uvicorn main:app --app-dir backend --host 0.0.0.0 --port $PORT`
- **Environment variables:** `GROQ_API_KEY`, plus the optional link variables above.

## Other projects

- [AI Interview Prep Coach](https://github.com/tanya-181/AI-interview-prep-coach)
- [Customer Support Automation Agent](https://github.com/tanya-181/Customer-support-ai-agent)
- [YouTube Video RAG Chatbot](https://github.com/tanya-181/Youtube-RAG-Chatbot)

## Author

Tanya Kumari: [GitHub](https://github.com/tanya-181)
[LinkedIn]([https://github.com/tanya-181](https://www.linkedin.com/in/tanya-kumari-28977321b))
