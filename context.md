# 🦆 Project Blueprint: The Bespoke AI Learning Platform

**Author:** Joe
**Status:** Planning Phase Complete — Ready for Development

---

## 1. Vision & Core Philosophy

This project is a deeply engineered, first-principles **Bespoke AI Learning Platform** designed to accelerate technical learning in C programming, systems architecture, statistics, and neural networks.

Instead of creating a generic "wrapper" that blindly forwards prompts to an external API, this platform isolates, parses, stores, and evaluates knowledge in a structured local-first database, using high-performance systems logic.

### 🎯 The "Why" Behind This Project
* **Systems-Level Mastery:** By bypassing high-level abstract libraries, we learn the mechanics of AI: vector similarity metrics, cache locality, and language inter-operability.
* **Active Socratic Learning:** Moving away from passive answers. The platform is designed to make you write code, struggle with syntax, and find your own "Aha!" moments.
* **Privacy & Local-First Freedom:** Sensitive study materials, draft projects, and transcripts stay on your personal hard drive—completely free and under your control.

---

## 2. Technical Stack Specification

Our architecture is split into a type-safe interactive UI, a fast asynchronous API coordinator, and a high-performance database/mathematical core.

| Layer | Technology | The "Why" (Engineering Justification) |
| :--- | :--- | :--- |
| **Frontend UI** | **Next.js (React) + TypeScript** | Next.js's file-based App Router removes routing boilerplate. TypeScript ensures strict data matching with backend models. |
| **Styling & Editor** | **Tailwind CSS + `shadcn/ui` + Monaco** | Quick visual development using Tailwind. Integrated Monaco Editor (the VS Code engine) for real-time browser code syntax highlighting. |
| **Backend API** | **Python FastAPI + Uvicorn** | An async-native, extremely lightweight web gateway. Highly optimized for streaming tokens and background tasks. |
| **Model Routing** | **LiteLLM** | Acts as an abstraction proxy. Translates uniform incoming request payloads into format-specific API calls (Gemini, LLaMA, Groq) via configuration variables. |
| **Relational Memory**| **SQLite (Local `bespoke_ai.db` File)** | A 100% free, zero-config relational storage system. Runs completely locally with rapid query execution and easy database file backups. |
| **Mathematical Engine**| **C++ Module & `pybind11`** | Bypasses Python performance bottlenecks. Custom flat-memory array calculations for vector searches, compiled directly into a native Python import module. |

---

## 3. Database Schema Design (SQLite)

We will use standard SQLite to manage our permanent database relationships. Chunks without a `project_id` are automatically recognized as **Global Scope**.

```sql
-- 1. Projects Table (Isolates your different study topics)
CREATE TABLE projects (
id TEXT PRIMARY KEY,
name TEXT NOT NULL UNIQUE,
created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Chat Sessions Table
CREATE TABLE chat_sessions (
id TEXT PRIMARY KEY,
project_id TEXT NOT NULL,
title TEXT NOT NULL,
created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

-- 3. Messages Table (Supports multiple agents in one thread)
CREATE TABLE messages (
id INTEGER PRIMARY KEY AUTOINCREMENT,
session_id TEXT NOT NULL,
sender TEXT CHECK(sender IN ('user', 'professor', 'assistant', 'rubber_duck')) NOT NULL,
content TEXT NOT NULL,
created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
FOREIGN KEY (session_id) REFERENCES chat_sessions(id) ON DELETE CASCADE
);

-- 4. Document Chunks Table (Holds text for RAG)
CREATE TABLE document_chunks (
id INTEGER PRIMARY KEY AUTOINCREMENT,
project_id TEXT, -- Nullable! Null means 'Global Scope'
file_name TEXT NOT NULL,
chunk_index INTEGER NOT NULL,
content TEXT NOT NULL,
vector_blob BLOB, -- Holds the raw binary float array of the 384-dim embedding
FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

-- 5. Performance / Experience Ledger (AI Memory of your progress)
CREATE TABLE experience_ledger (
id INTEGER PRIMARY KEY AUTOINCREMENT,
project_id TEXT NOT NULL,
metric_type TEXT NOT NULL, -- e.g., 'compiler_error', 'successful_run', 'quiz_score'
details TEXT NOT NULL, -- JSON string storing error messages or scores
recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);
```

---

## 4. Key Feature Implementation Designs

### 4.1 Split-Screen Interactive Sandbox
* **Behavior:** The screen is divided vertically. The left pane holds the AI conversation thread. The right pane runs a fully functional code editor displaying a terminal output block.
* **Implementation:** The user writes code (C or Python) and clicks "Run." The backend writes the code to a temporary file, starts an isolated sandbox process (e.g., standard subprocesses or local Docker runs), compiles, runs, and captures the execution outputs or errors, returning them to the UI terminal.

### 4.2 Multi-Agent Socratic Dialogues
* **Behavior:** Two distinct personas teach you inside a single thread.
* **Implementation:**
* **The Professor (Gemini 1.5 Pro):** Demanding, authoritative, and strict. Rates code submissions, grades quizzes, and holds rigorous expectations.
* **The Study Buddy (Gemini 1.5 Flash):** Collaborative, friendly, and patient. Translates the Professor's heavy feedback and walks you through mistakes using Socratic questioning.
* The backend changes system prompts and model endpoints dynamically based on user interaction (e.g. clicking "Submit for Grading" vs normal typing).

### 4.3 Scoped Retrieval-Augmented Generation (RAG)
* **Behavior:** When searching your local notes, the AI pulls from both general concepts (Global) and specific folders (Project) without context bleed.
* **Implementation:** The user's query is embedded into a 384-float vector. The backend runs a query filter on SQLite (`project_id = active OR project_id IS NULL`), extracts the matched raw vector binaries, and passes them to our C++ engine. The C++ module computes cosine similarity across the contiguous float memory block and returns the best results.

### 4.4 Hands-Free Rubber Duck Mode 🦆
* **Behavior:** Activated with a simple 🦆 click. The AI goes silent, allowing you to explain your code bugs aloud.
* **Implementation:** When on, the UI listens via the browser's mic. Speech-to-Text transcribes your vocal thoughts, which FastAPI logs to the database for future Assistant context. The server bypasses standard LLM reasoning entirely, and outputs a simple `"Quack."` through the screen and speaker.

---

## 5. Development Phases & Milestones

We will execute this project incrementally to make the build clean, logical, and highly rewarding:

### ⚙️ Phase 1: The Core Pipeline & Storage (Backend Focus)
* **Goal:** Build the FastAPI architecture, configure the SQLite relational schemas, code the text chunker, and run a pure Python vector similarity calculation (using NumPy) as our baseline.
* **Target:** You can ingest text files, chunk them into the database, search for keywords via vector coordinates, and return the correct matches in a terminal.

### 💻 Phase 2: The Interactive Frontend & Compiler (UI Focus)
* **Goal:** Spin up the Next.js TypeScript folder structure, set up Tailwind and Monaco, and build the sandbox backend executor (compiling/running code securely).
* **Target:** You can write C code in your browser, compile it, run it, and see live results alongside a streaming chat container.

### 🧠 Phase 3: The C++ Revolution & Advanced Features (Systems Focus)
* **Goal:** Rewrite similarity math in pure C++, bind it to Python using `pybind11`, implement our dual-agent system prompts, and hook up the Web Speech APIs for TTS/STT.
* **Target:** The entire, high-performance, personalized AI learning platform is fully complete and running locally on your computer!