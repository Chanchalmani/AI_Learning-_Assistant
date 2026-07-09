# 🤖 AI Learning Assistant

An AI-powered Learning Assistant that generates **personalized learning roadmaps**, recommends **portfolio-ready projects**, and provides **context-aware AI mentoring** through conversational interactions.

Built using **FastAPI**, **Ollama (Llama 3.2)**, **ChromaDB**, and **SQLite**, the application combines Large Language Models (LLMs) with Retrieval-Augmented Generation (RAG) to deliver tailored learning experiences while maintaining conversation history.

## What It Does

- `POST /roadmap` creates a structured learning roadmap from a learner profile.
- `POST /project` recommends a project from either a stored roadmap or an ad hoc goal and skill list.
- `POST /chat` answers follow-up questions using conversation history plus retrieved roadmap context.
- `GET /health` returns a simple service health check.

---

## ✨ Features

- 🎯 Personalized learning roadmap generation
- 📚 AI-generated portfolio project recommendations
- 💬 Context-aware AI learning assistant
- 🧠 Retrieval-Augmented Generation (RAG) using ChromaDB
- 📂 Persistent roadmap and chat history using SQLite
- 🔍 Semantic search with embedding model
- ⚡ FastAPI REST APIs with Swagger documentation
- 🏠 Fully local LLM execution using Ollama

---

# 🏗️ Architecture Overview

```
                           +----------------------+
                           |      Client/App      |
                           |  (Web/Postman/etc.)  |
                           +----------+-----------+
                                      |
                                      | HTTP Requests
                                      ▼
                           +-----------------------+
                           |       FastAPI         |
                           |    REST Endpoints     |
                           +-----------------------+
                             |         |         |
              ---------------          |          ----------------
              |                        |                         |
              ▼                        ▼                         ▼
       Roadmap Service         Project Service          Chat Service
              |                        |                         |
              |                        |                         |
              ▼                        ▼                         ▼
        Prompt Builder          Prompt Builder          Prompt Builder
              |                        |                         |
              +-----------+------------+------------+------------+
                          |                         |
                          ▼                         ▼
                  Ollama (Llama 3.2)       ChromaDB Vector Search
                     Local LLM              (Roadmap Retrieval)
                          |                         |
                          +------------+------------+
                                       |
                                       ▼
                              SQLite Database
                     (Roadmaps, Sessions, Chat History)
```

---

## 🔄 Architecture Flow

1. User submits learning details.
2. FastAPI validates the request using Pydantic models.
3. Prompt templates generate task-specific prompts.
4. Ollama (Llama 3.2) generates structured JSON responses.
5. Roadmap information is stored in SQLite.
6. Roadmap content is embedded and indexed in ChromaDB.
7. During chat, relevant roadmap context is retrieved using semantic search.
8. The LLM generates personalized responses using both retrieved context and conversation history.
9. JSON response is returned to the client.

---

# 📁 Project Structure

```
AI-Learning-Assistant
│
├── app/
│   ├── api/
│   ├── database/
│   ├── models/
│   ├── prompts/
│   ├── schemas/
│   ├── services/
│   └── utils/
│
├── data/
│   ├── chroma/
│   └── learning_assistant.db
│
├── templates.py
├── test_api.py
├── use_case_demo.py
├── requirements.txt
├── .env
└── README.md
```

---

## Setup Instructions

1. Create and activate a virtual environment.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies.

```powershell
pip install -r requirements.txt
```

3. Make sure Ollama is running and Llama 3 is available.

```powershell
ollama list
ollama run llama3.2:3b
```

4. Create a `.env` file from `.env.example`.

```powershell
Copy-Item .env.example .env
```

Defaults:

```text
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=llama3.2:3b
OLLAMA_EMBEDDING_MODEL=llama3.2:3b
```

5. Start the API.

```powershell
uvicorn main:app --reload
```

The API will run at `http://127.0.0.1:8000`.

## Example Requests

Create a roadmap:

```json
{
  "goal_title": "Become a backend AI engineer",
  "experience": "intermediate",
  "known_skills": ["Python", "REST APIs"],
  "learning_style": "hands_on",
  "weekly_hours": 8
}
```

Recommend a project:

```json
{
  "roadmap_id": "returned-roadmap-id"
}
```

Ask a roadmap-aware follow-up:

```json
{
  "roadmap_id": "returned-roadmap-id",
  "session_id": "optional-existing-session-id",
  "message": "What should I study first this week?"
}
```

## Data Model

SQLite stores:

- Generated roadmaps as JSON payloads keyed by `roadmap_id`.
- Conversation messages keyed by `session_id` and `roadmap_id`.

ChromaDB stores:

- Chunked roadmap tasks and subtasks.
- Metadata with `roadmap_id` so chat retrieval stays scoped to the active roadmap.

## Prompt Strategy

Llama 3 is instructed to return strict JSON for each endpoint through Ollama's JSON response mode. The service validates every response with Pydantic before returning it to the caller. If the model returns malformed JSON or a shape that does not match the expected schema, the API responds with a structured error.

## RAG Strategy

When a roadmap is created, each task is converted into a retrieval document containing:

- Roadmap goal
- Skill name
- Task description
- Estimated hours
- Subtasks
- Resources

During chat, the user's message is embedded and matched against roadmap chunks filtered by `roadmap_id`. The most relevant chunks are inserted into the coach prompt along with recent conversation history.

## Why Retrieval-Augmented Generation?

Using only an LLM causes responses to forget the learner's personalized roadmap over multiple interactions.

To overcome this, roadmap tasks are embedded into ChromaDB.

During chat:

1. User question is embedded.
2. Similar roadmap chunks are retrieved.
3. Retrieved context is injected into the prompt.
4. The LLM answers using personalized roadmap information.

This approach significantly improves response relevance while reducing hallucinations.

## Verification

After the server is running, use:

```powershell
python test_api.py
```

The full script checks validation cases, creates a roadmap, asks for projects, sends chat messages, and verifies that a chat session can continue.

For a faster check that does not call the local model, use:

```powershell
python test_api.py --quick
```

The quick script checks health, validation failures, and missing-roadmap responses.

You can also open interactive API docs at:

```text
http://127.0.0.1:8000/docs
```


---

# 📡 API Endpoints

## Generate Roadmap

```
POST /roadmap
```

Generates a personalized learning roadmap.

---

## Recommend Project

```
POST /project
```

Recommends a portfolio project based on the learner's roadmap.

---

## AI Chat

```
POST /chat
```

Provides context-aware mentoring using RAG and conversation history.

---

## Health Check

```
GET /health
```

Checks API status.

---

# 🧠 Assumptions Made

The application was developed with the following assumptions:

- `weekly_hours` must be greater than `0`.
- `experience` must be `beginner`, `intermediate`, or `advanced`.
- `learning_style` must be `visual`, `reading`, `hands_on`, or `mixed`.
- Ollama must be running locally for the AI-backed endpoints.
- `OLLAMA_EMBEDDING_MODEL` defaults to `llama3.2:3b`. If you already have a dedicated embedding model such as `nomic-embed-text`, you can set that instead.

---

# 🤖 AI Tools / Frameworks Used

| Tool | Purpose |
|------|---------|
| **FastAPI** | REST API framework |
| **Pydantic** | Request validation and schema enforcement |
| **Ollama** | Local LLM inference |
| **Llama 3.2 (3B)** | Roadmap, project, and chat generation |
| **nomic-embed-text** | Text embedding model |
| **ChromaDB** | Vector database for semantic retrieval |
| **SQLite** | Stores roadmaps, chat sessions, and metadata |
| **SQLAlchemy** | Database ORM |
| **Uvicorn** | ASGI server |
| **Requests** | API testing and demo scripts |

---

# 📝 Prompt Design Decisions

The application uses **three specialized prompts** instead of one generic prompt to improve response quality and maintain a consistent JSON structure.

---

## 1. Roadmap Prompt

The roadmap prompt creates a structured learning path using the learner's:

- Goal
- Experience
- Existing skills
- Learning style
- Weekly availability

It instructs the model to generate:

- Learning summary
- Skills
- Tasks
- Subtasks
- Resources
- Milestones

### Why?

Separating roadmap generation ensures every learner receives a consistent, structured curriculum that can be directly parsed into the application.

---

## 2. Project Recommendation Prompt

The project prompt uses the learner's roadmap as context and generates a portfolio-ready project including:

- Title
- Difficulty
- Overview
- Learning outcomes
- Requirements
- Implementation steps
- Extension ideas

### Why?

Projects are aligned with the learner's progress rather than being randomly generated, making recommendations more relevant and practical.

---

## 3. Chat Prompt

The chat prompt combines:

- Retrieved roadmap context (RAG)
- Conversation history
- Current learner question

It instructs the LLM to:

- Answer using roadmap context whenever possible
- Provide actionable learning guidance
- Suggest meaningful follow-up questions
- Return structured JSON

### Why?

Combining semantic retrieval with conversation history enables personalized mentoring while maintaining consistency across multiple chat sessions.

---

## 4. Strict JSON Responses

Every prompt explicitly instructs the LLM to return **JSON only**.

### Benefits

- Reliable parsing
- Easy validation using Pydantic
- Minimal post-processing
- Consistent API responses
- Better frontend integration

---

# 📦 Technologies Used

- Python
- FastAPI
- Ollama
- Llama 3.2
- ChromaDB
- SQLite
- SQLAlchemy
- Pydantic
- Uvicorn

---

# 🚀 Future Improvements

- User authentication and authorization
- Multi-user support
- PDF roadmap export
- Interactive web frontend
- Progress tracking dashboard
- Learning analytics
- Resource recommendation engine
- Cloud deployment using Docker and Kubernetes

---