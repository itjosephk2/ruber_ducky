# Milestone 1 plan: chat with two personas

**Status: complete** (steps 0–10, September 2026). The README has the overview; this file keeps the decisions and the build steps.

Goal: a chat UI where two personas, Professor and Study Buddy (each a system prompt), take part in the same conversation, with conversations saved in SQLite. `@prof` / `@buddy` choose who replies; otherwise a small router model decides.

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
│   │   ├── routing.py         # who replies: @mentions, then router model, then fallback
│   │   ├── prompting.py       # a conversation as one persona sees it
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
        │   ├── page.tsx       # start a new chat
        │   └── c/[id]/page.tsx  # one conversation
        ├── components/        # Sidebar, MessageList, MessageInput (with @mention hints)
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
   - `conversations`: id, title, created_at, updated_at
   - `messages`: id, conversation_id, role, persona, model, content, status, routed_by, route_reason, created_at

   IDs are UUID strings. They look nicer in URLs and don't reveal how many conversations exist.

   Column details (settled in step 2):

   | Detail | Choice | Why |
   |---|---|---|
   | `role` | `user` / `assistant` | Matches LiteLLM's message format, so rows go straight into a model call. No `system`, since the persona prompt isn't stored. |
   | `status` | `complete` / `incomplete` | Covers Stop and stream errors (decision 6). |
   | Enums | Stored as plain strings | A new value later needs no table rebuild. |
   | `persona` (on messages) | A string ID like `professor`; null for the user's messages, enforced by a CHECK constraint | Points at a Markdown file, not a table. Moved from conversations to messages in step 5 so both personas can share a conversation. |
   | `model` (on messages) | A `model_catalog.toml` id like `local` | Records which model wrote each reply, so models can be compared in one chat. |
   | `routed_by`, `route_reason` | `mention` / `model` / `fallback`, plus a short reason | Makes wrong routing picks visible, and gives data to tune the router. |
   | `title` | Nullable | Set from the first message in step 5. |
   | Deleting a conversation | Cascades to its messages | Enforced by the database (`ON DELETE CASCADE`, with SQLite's foreign keys switched on per connection). |
   | Index | `(conversation_id, created_at)` | Loading a chat's history in order is the most common query. |
   | Timestamps | UTC, set by the app, always timezone-aware in Python | SQLite has no timezone support, so a small column type (`UTCDateTime`) adds UTC back on read. |

   The schema will grow in later milestones. Alembic runs in batch mode (SQLite rebuilds a table to change it), and constraints have predictable names, so those changes are routine migrations.
2. **Both personas share a conversation, and system prompts aren't stored as messages.** Each reply records which persona wrote it. The persona's prompt is added at the start of the message list on every call, so improving a prompt improves old conversations too.

   Model APIs only know "user" and "assistant", so `prompting.py` shows the chat from the replying persona's point of view: its own replies are "assistant"; the user's messages and the other persona's replies are "user", the latter labelled `[Professor]: ...`. Consecutive same-role turns are merged, because several providers require the two roles to alternate.
3. **Who replies (`routing.py`).** In order: `@mentions` (exact, instant and free, so they always win; mentioning both gets two replies in that order), then a small router model (step 5b), then a fallback to whoever replied last, or the Professor in a new conversation. The choice and its reason are stored on each reply.
3b. **Models are chosen per persona.** `model_catalog.toml` lists the usable models (local via Ollama, Gemini, Claude, GPT) by short id. For each reply the model is: the UI's choice for that persona (sent with the message), else the persona file's `model:`, else `DEFAULT_MODEL` (`local`, free). `GET /models` reports which models are usable right now (API key set, or Ollama running), and a reply whose model is unusable gets a clear error instead of a failed call. The router has its own `ROUTER_MODEL`, so choosing a paid chat model doesn't make routing cost money.
4. **Async end to end.** LiteLLM streaming (`acompletion(stream=True)`) is async, so the database uses async SQLAlchemy with `aiosqlite`. Mixing a sync database into an async stream works, but it's a common source of subtle bugs.
5. **Streaming uses Server-Sent Events (SSE) over a POST request.** The browser's built-in `EventSource` only supports GET, so the frontend uses `fetch` and reads the response stream itself (about 30 lines in `stream.ts`). I'm deliberately not using the Vercel AI SDK's `useChat`: it's convenient, but it hides exactly the part you want to learn.
6. **When to save.** The user's message is saved before the model call. Tokens are collected during the stream and the assistant message is saved once at the end. If the stream fails or you hit Stop, the partial text is saved with `status="incomplete"` rather than lost. On Stop, the model request is closed too, so it stops costing tokens.
7. **The frontend calls FastAPI directly, with CORS enabled.** The alternative is Next.js rewrites, which proxy requests and avoid CORS. But that proxy can buffer or compress SSE, which quietly breaks streaming.
8. **Migrations with Alembic from day one.** The schema will change in later milestones. Starting with migrations costs about 10 minutes now and saves you from deleting your database later.

## API for this milestone

| Method | Path | Purpose |
|---|---|---|
| GET | `/personas` | List the personas (id, name, description, default model) |
| GET | `/models` | List the models and whether each is usable right now |
| GET | `/conversations` | Sidebar list |
| POST | `/conversations` | Create an empty conversation |
| GET | `/conversations/{id}` | A conversation with its messages |
| POST | `/conversations/{id}/messages` | Send `{content, models?}` (`models` picks a model per persona) and get an SSE stream back: `user_message`, `route`, then per reply `reply_start`, `token`..., `reply_end`, and finally `done` (or `error`) |
| PATCH | `/conversations/{id}` | Rename: `{title}` (added in step 11) |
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
5. **Multi-persona streaming endpoint.** Move `persona` onto messages (a migration that copies existing data), route by `@mention` with a fallback, build each persona's view of the chat, stream SSE events, and save each reply. Set the conversation title from the first message. `MOCK_LLM=true` fakes replies for work without an API key.
   - *Done when:* `curl -N` shows tokens arriving one by one, `@prof @buddy` gets two replies where the second can see the first, and the conversation reloads correctly afterwards.

   5b. **Router model.** When nothing is mentioned, a small cheap model (`ROUTER_MODEL`) picks the Professor, the Study Buddy or both, with a one-line reason. Any failure falls back as in step 5.
   - *Done when:* un-mentioned messages are routed sensibly, and a broken router still gets a reply.
6. **Backend tests.** Use pytest with an in-memory SQLite database. LiteLLM's `mock_response` parameter gives predictable responses without API calls or cost.
   - *Done when:* the tests pass offline.
7. **Frontend data layer.** Write `types.ts` to match `schemas.py`, `api.ts`, and the sidebar.
   - *Done when:* you can create a conversation from the UI and see it in the sidebar.
8. **Chat view.** Load the history, send a message, parse the stream, and update the reply as tokens arrive.
   - *Done when:* a full conversation streams live and survives a page refresh.
9. **Polish.** Add Markdown rendering (`react-markdown`), a Stop button (`AbortController`), auto-scroll, error messages, and a persona name and colour on each reply, `@mention` hints in the input, a model picker for each persona (remembered between visits), and the model's name on each reply.
10. **README.** Add a simple architecture diagram, the decisions above, and setup steps. For a portfolio, the "why" is worth as much as the code.
11. **Modern UI, chat titles and renaming** (added after the original plan). Replies without bubbles, a single composer card, and a home page that is just the message box (the chat is created when you send). After the first exchange the router model titles the chat (`titles.py`, a `title` SSE event); a failure keeps the first-message title. `PATCH /conversations/{id}` renames without bumping `updated_at`, and an auto-title only replaces its own placeholder, so a user's name always wins.

## Out of scope for this milestone

Auth, editing or regenerating messages, token and cost tracking, and deployment. The schema leaves room for all of them.
