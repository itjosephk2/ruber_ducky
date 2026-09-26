# Milestone 1 plan: chat with two personas

Goal: a chat UI with two personas, Professor and Study Buddy (each a system prompt), with conversations saved in SQLite.

## Folder structure

```
rubber-duck/
├── README.md                  # setup, architecture sketch, decisions log
├── .gitignore
├── backend/
│   ├── pyproject.toml         # managed with uv
│   ├── .env.example           # API keys, model name, DB path
│   ├── alembic.ini
│   ├── alembic/               # DB migrations
│   ├── app/
│   │   ├── main.py            # creates the FastAPI app, CORS, mounts routers
│   │   ├── config.py          # settings from env (pydantic-settings)
│   │   ├── db.py              # engine, session dependency
│   │   ├── models.py          # SQLAlchemy tables
│   │   ├── schemas.py         # Pydantic request/response shapes
│   │   ├── llm.py             # the only file that imports LiteLLM
│   │   ├── personas/
│   │   │   ├── __init__.py    # loads the persona files into a registry
│   │   │   ├── professor.md
│   │   │   └── study_buddy.md
│   │   └── routers/
│   │       ├── personas.py
│   │       └── conversations.py
│   └── tests/
└── frontend/
    ├── package.json
    ├── .env.local.example     # NEXT_PUBLIC_API_URL
    └── src/
        ├── app/
        │   ├── layout.tsx     # shell with the sidebar
        │   ├── page.tsx       # new chat: pick a persona
        │   └── c/[id]/page.tsx  # one conversation
        ├── components/        # Sidebar, PersonaPicker, MessageList, MessageInput
        └── lib/
            ├── api.ts         # typed fetch wrappers
            ├── stream.ts      # SSE parsing
            └── types.ts
```

Why this layout:
- **`backend/` and `frontend/` sit side by side in one repo.** They're separate apps with separate toolchains, but one repo means one README, one git history, and a single link for your portfolio.
- **`llm.py` is the only file that touches LiteLLM.** When you switch to local models, the change should be one setting (the model string, e.g. `ollama/llama3`). The routes never need to know which provider answered.
- **Personas are Markdown files, not database rows or Python strings.** Prompts get edited more than anything else in an LLM app. As plain files they're easy to edit and git diffs of them are readable. You can move them into the DB later if you want to edit them from the UI.
- **`models.py` and `schemas.py` are separate.** One describes what's stored, the other what goes over the wire. Keeping them apart stops a database change from silently changing your API.

## Key design decisions

1. **Data model.** Two tables:
   - `conversations`: id, title, persona, created_at, updated_at
   - `messages`: id, conversation_id, role, content, status, created_at

   IDs are UUID strings. They look nicer in URLs and don't reveal how many conversations exist.

   Column details (settled in step 2):

   | Detail | Choice | Why |
   |---|---|---|
   | `role` | `user` / `assistant` | Matches LiteLLM's message format, so rows go straight into a model call. No `system`, since the persona prompt isn't stored. |
   | `status` | `complete` / `incomplete` | Covers Stop and stream errors (decision 5). |
   | Enums | Stored as plain strings | A new value later needs no table rebuild. |
   | `persona` | A string ID like `professor` | Points at a Markdown file, not a table. |
   | `title` | Nullable | Set from the first message in step 5. |
   | Deleting a conversation | Cascades to its messages | Enforced by the database (`ON DELETE CASCADE`, with SQLite's foreign keys switched on per connection). |
   | Index | `(conversation_id, created_at)` | Loading a chat's history in order is the most common query. |
   | Timestamps | UTC, set by the app, always timezone-aware in Python | SQLite has no timezone support, so a small column type (`UTCDateTime`) adds UTC back on read. |

   The schema will grow in later milestones. Alembic runs in batch mode (SQLite rebuilds a table to change it), and constraints have predictable names, so those changes are routine migrations.
2. **The persona is fixed per conversation, and the system prompt isn't stored as a message.** It's added to the start of the message list on every call. If you improve a prompt, old conversations get the new version, and history stays clean.
3. **Async end to end.** LiteLLM streaming (`acompletion(stream=True)`) is async, so the database uses async SQLAlchemy with `aiosqlite`. Mixing a sync database into an async stream works, but it's a common source of subtle bugs.
4. **Streaming uses Server-Sent Events (SSE) over a POST request.** The browser's built-in `EventSource` only supports GET, so the frontend uses `fetch` and reads the response stream itself (about 30 lines in `stream.ts`). I'm deliberately not using the Vercel AI SDK's `useChat`: it's convenient, but it hides exactly the part you want to learn.
5. **When to save.** The user's message is saved before the model call. Tokens are collected during the stream and the assistant message is saved once at the end. If the stream fails or you hit Stop, the partial text is saved with `status="incomplete"` rather than lost.
6. **The frontend calls FastAPI directly, with CORS enabled.** The alternative is Next.js rewrites, which proxy requests and avoid CORS. But that proxy can buffer or compress SSE, which quietly breaks streaming.
7. **Migrations with Alembic from day one.** The schema will change in later milestones. Starting with migrations costs about 10 minutes now and saves you from deleting your database later.

## API for this milestone

| Method | Path | Purpose |
|---|---|---|
| GET | `/personas` | List the personas (id, name, description) |
| GET | `/conversations` | Sidebar list |
| POST | `/conversations` | Create a conversation with `{persona}` |
| GET | `/conversations/{id}` | A conversation with its messages |
| POST | `/conversations/{id}/messages` | Send `{content}` and get an SSE stream back |
| DELETE | `/conversations/{id}` | Delete a conversation (optional, cheap) |

## Step-by-step plan

Each step ends with a check you can run, so you always know it works before moving on.

0. **Scaffold.** Set up `.gitignore` and the README, create the backend with `uv init`, and the frontend with `create-next-app` (TypeScript, Tailwind, App Router).
   - *Done when:* both dev servers start.
1. **Backend skeleton.** Add `config.py`, `main.py` with a `/health` route, and CORS for `localhost:3000`.
   - *Done when:* `curl localhost:8000/health` responds.
2. **Database layer.** Write the models, the async session dependency, and the first Alembic migration.
   - *Done when:* `alembic upgrade head` creates the tables. Check with `sqlite3 rubber_duck.db .schema`.
3. **Personas and the LLM wrapper.** Load the persona files and write `llm.stream_chat(messages, model)`. Test them from a throwaway script before adding HTTP, so any bug is clearly in the model-calling code and not in the web layer.
   - *Done when:* the script prints tokens as they arrive.
4. **Conversation endpoints, no streaming yet.** Build everything in the table except the message endpoint.
   - *Done when:* it all works from FastAPI's built-in `/docs` page.
5. **Streaming endpoint.** Save the user message, load the history, add the system prompt, stream SSE events (`token`, `done`, `error`), and save the assistant reply. Set the conversation title from the first message.
   - *Done when:* `curl -N` shows tokens arriving one by one, and the conversation reloads correctly afterwards.
6. **Backend tests.** Use pytest with an in-memory SQLite database. LiteLLM's `mock_response` parameter gives predictable responses without API calls or cost.
   - *Done when:* the tests pass offline.
7. **Frontend data layer.** Write `types.ts` to match `schemas.py`, `api.ts`, and the sidebar and persona picker.
   - *Done when:* you can create a conversation from the UI and see it in the sidebar.
8. **Chat view.** Load the history, send a message, parse the stream, and update the reply as tokens arrive.
   - *Done when:* a full conversation streams live and survives a page refresh.
9. **Polish.** Add Markdown rendering (`react-markdown`), a Stop button (`AbortController`), auto-scroll, error messages, and a persona badge on each conversation.
10. **README.** Add a simple architecture diagram, the decisions above, and setup steps. For a portfolio, the "why" is worth as much as the code.

## Out of scope for this milestone

Auth, LLM-generated titles, switching models from the UI, editing or regenerating messages, token and cost tracking, and deployment. The schema leaves room for all of them.
