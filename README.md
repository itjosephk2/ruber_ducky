# rubber-duck

A personal LLM study app. Chat with a **Professor** or a **Study Buddy**. Each persona is a system prompt, and conversations are saved locally.

Built as a learning and portfolio project.

## Stack

- **Frontend:** Next.js (App Router, TypeScript, Tailwind)
- **Backend:** FastAPI (Python)
- **Database:** SQLite
- **Models:** [LiteLLM](https://github.com/BerriAI/litellm), which uses cloud models now and makes a later switch to local models a one-line config change.

## Project layout

```
backend/    FastAPI app, database, persona prompts
frontend/   Next.js chat UI
docs/       plans and design notes
context.md  the long-term blueprint for the full platform (project.pdf is the same, as a PDF)
c/          C exercises from learning systems programming (txt/ holds plain-text copies)
```

## Running locally

Requires [uv](https://docs.astral.sh/uv/) and Node.js 20+.

**Backend** (http://localhost:8000, API docs at `/docs`):

```bash
cd backend
cp .env.example .env   # then add your API key
uv sync
uv run alembic upgrade head   # create or update the SQLite database
uv run uvicorn app.main:app --reload
```

**Frontend** (http://localhost:3000):

```bash
cd frontend
cp .env.local.example .env.local
npm install
npm run dev
```

The current milestone and build steps are in [docs/PLAN.md](docs/PLAN.md).

## Design decisions

The reasoning behind the main choices is in [docs/PLAN.md](docs/PLAN.md#key-design-decisions).
