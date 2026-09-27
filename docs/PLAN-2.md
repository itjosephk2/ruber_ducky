# Milestone 2 plan: subjects, modules and syllabuses

**Status: agreed, not started.** Milestone 1 is in [PLAN.md](PLAN.md).

Goal: organise study the way a course is organised. A **subject** (e.g. "Computer Science") holds **modules** (e.g. "Systems Programming in C"), and each module has a **syllabus**. Chats inside a module stay focused on that module's syllabus, while chats at the subject level can range across the whole subject. The tutors know which level they're at and can search the notes you've added there.

## The idea

| Level | Holds | A chat here is for… | What the tutors are given |
|---|---|---|---|
| **Subject** | A brief, its modules, general chats, notes | Big-picture and cross-module questions ("how do pointers relate to what we did in Architecture?") | The subject brief, plus a short outline of its modules |
| **Module** | A brief, a **syllabus**, focused chats, notes | Working through the module's topics | The subject brief, the module brief and the syllabus, with an instruction to stay within it |
| *(no subject)* | Loose chats | Quick one-off questions | Nothing extra (how chats work today) |

**The syllabus is what keeps a module focused.** It's an ordered list of topics, each with optional learning outcomes, e.g. "3. Pointers and addresses: explain `&` and `*`, trace a double pointer, spot a dangling pointer". Module chats get it in the system prompt with instructions to:
- relate answers to the syllabus ("this is topic 3; topic 5 builds on it"),
- teach to the learning outcomes, not past them, unless asked,
- point out when a question falls outside the module, and suggest the subject level for it,
- suggest what to study next when you ask.

Because topics are rows rather than free text, milestone 3 can record progress per topic ("covered", "shaky", quiz scores) without reworking anything. That's the blueprint's experience ledger, attached to something concrete.

**Notes** follow the same levels. A module chat searches that module's notes, the subject's notes and global notes. A subject chat searches the subject's notes and all its modules' notes. A loose chat searches global notes only.

## Key design decisions

1. **Exactly two levels: subject → module.** Arbitrary nesting (folders in folders) is more flexible, but it has no clear meaning for the tutors. Which brief applies three levels down, and what "stay focused" means for a folder of folders are both unclear. Two named levels mirror how courses really work and keep prompts, search scope and the UI simple. A subject with no modules is fine (it acts like a single project).
2. **Two tables, `subjects` and `modules`, not one self-referencing table.** A single `folders` table with `parent_id` saves a table, but then the code has to enforce "max depth 2" and "only modules have syllabuses" by hand. Separate tables make both true by construction, and the names match the UI.
3. **A chat stores `subject_id` and optional `module_id`.** Subject-level chats have only `subject_id`, and module chats have both. The API checks that a chat's module belongs to its subject. Storing both makes search scopes and sidebar queries one-liners, without joins through modules.
4. **Deleting a subject or module deletes everything inside it, after a clear warning.** A module takes its syllabus, chats (with their messages) and notes with it. A subject also takes its modules and everything in them (`ON DELETE CASCADE` all the way down). Deleting a container and finding its contents scattered elsewhere is surprising, so a delete does what it says. The safety is in the warning:
   - It lists exactly what will go, e.g. *"Delete Computer Science? This deletes 3 modules, 14 chats and 6 notes. This can't be undone."*, using counts from the backend, so it can't understate.
   - It offers two ways out: **Delete everything**, or **Restructure first**, which cancels and opens the subject or module page so you can "Move to…" the chats you want to keep.
   - "Delete everything" is styled as destructive and never the default button, so pressing Enter can't trigger it.
5. **Briefs are free text; the syllabus is structured.** A brief ("second year, exam 12 Jan, I learn best from worked examples") is read by a model, so free text is fine and flexible. The syllabus is rows (`position`, `title`, `outcomes`) because the UI reorders it and milestone 3 attaches progress to each topic.
6. **You can draft a syllabus from a module description.** Paste the official module outline, and the router model drafts topics and outcomes for you to edit before saving. Typing a 12-topic syllabus by hand is the likeliest reason not to use the feature. This is optional (step 5) and nothing depends on it.
7. **Context is assembled in one place: `app/study_context.py`.** Given a chat, it returns the prompt sections for its level (subject brief, module brief, syllabus, module outline). `prompting.py` and `routing.py` both call it, so the Professor, Study Buddy and router always see the same context. Like persona prompts, it's read on every reply, so editing a syllabus improves existing chats.
8. **Notes: `.md` and `.txt` only; embeddings from Ollama's `all-minilm`** (384 floats, free and local, called through `llm.py`). Vectors are stored as float32 blobs in SQLite and searched with NumPy cosine similarity. This is a deliberate baseline that milestone 3's C++ engine must match. At study-notes scale a full scan takes milliseconds, so no vector database is needed. `sentence-transformers` would add about 1 GB of PyTorch to the backend.
9. **Chunks follow the notes' structure.** Split on Markdown headings, then paragraphs, at about 800 characters with a small overlap. Code blocks are never split. Each chunk keeps its heading path ("Week 3 › Pointers"), so the model knows where the text came from.
10. **Retrieval runs on every message, with a cut-off; replies record their sources.** The new message (plus the previous one, for follow-ups) is embedded. Up to 5 chunks above a similarity threshold go into the replying persona's prompt, and nothing is added when nothing clears it. Replies store `sources`, and the UI shows "From your notes: week3.md › Pointers" under them. Model-driven search (tool use) is more flexible, but small local models are unreliable at tool calls.
11. **New code goes in packages by feature:** `app/study/` (subjects, modules, syllabus, context) and `app/notes/` (ingest, chunking, embedding, search). The existing chat modules stay as they are.

## Data model

```
subjects         id, name, brief, created_at, updated_at
modules          id, subject_id (FK CASCADE), name, brief, position, created_at, updated_at
syllabus_topics  id, module_id (FK CASCADE), position, title, outcomes (nullable)
conversations    + subject_id (nullable, FK CASCADE), module_id (nullable, FK CASCADE)
notes            id, subject_id (nullable), module_id (nullable), filename, content, created_at
                 (both null = global; FK CASCADE)
note_chunks      id, note_id (FK CASCADE), chunk_index, heading, content, embedding (BLOB)
messages         + sources (JSON, nullable)
```

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/subjects` | Subjects with their modules (the sidebar tree) |
| POST / PATCH / DELETE | `/subjects[/{id}]` | Create `{name, brief?}`, edit, delete (with everything inside) |
| GET | `/subjects/{id}` | A subject: brief, modules, subject-level chats, notes, and `contains` counts |
| POST / PATCH / DELETE | `/modules[/{id}]` | Create `{subject_id, name, brief?}`, edit (incl. `position`), delete (with everything inside) |
| GET | `/modules/{id}` | A module: brief, syllabus, chats, notes, and `contains` counts |
| PUT | `/modules/{id}/syllabus` | Replace the syllabus: `[{title, outcomes?}, ...]` in order |
| POST | `/modules/{id}/syllabus/draft` | Draft topics from `{description}` (not saved) |
| POST | `/conversations` | Now takes optional `{subject_id, module_id}` |
| PATCH | `/conversations/{id}` | Now also moves a chat: `{subject_id, module_id}` |
| POST / GET / DELETE | `/notes[/{id}]` | Upload `.md`/`.txt` at a level, list a level's notes, delete |

`contains` is `{modules, chats, notes}` counted over everything nested inside (a subject's chats include its modules' chats). The delete warning shows these numbers.

Replacing the whole syllabus with one `PUT` (instead of one endpoint per topic) keeps reordering trivial: the editor sends the list as it looks.

## UI

- **Sidebar:** a tree. Subjects expand to show their modules first, then the subject's general chats. Modules expand to show their chats. Loose chats sit below under "Chats". Every chat keeps rename and delete, and gets "Move to…".
- **Deleting:** from the sidebar or a page, a dialog with the `contains` counts and two buttons, **Restructure first** (the default) and **Delete everything** (red).
- **Subject page (`/s/[id]`):** name and brief (edit in place), a message box that starts a subject-level chat, the module list with "Add module", recent chats, notes.
- **Module page (`/m/[id]`):** name, brief, the **syllabus editor** (add, edit, drag to reorder, "Draft from description"), a message box for a module chat, chats, notes.
- **Chat header:** a breadcrumb, *Computer Science › Systems Programming*, each part linking to its page.
- **Replies:** a "From your notes: …" line when sources were used.

## Step-by-step plan

Each step ends with passing tests and something you can try in the app.

**Part A: subjects, modules and syllabuses**

1. **Data layer.** Add `subjects`, `modules` and `syllabus_topics`, the chat columns, and the migration.
   - *Done when:* migration tests pass, and deleting a subject removes its modules, syllabuses, chats and messages, while other subjects and loose chats are untouched.
2. **API.** Add subject and module CRUD with `contains` counts, the syllabus `PUT`, and creating and moving chats (with the module-belongs-to-subject check).
   - *Done when:* API tests cover each endpoint, moves, mismatched ids, and that `contains` matches exactly what a delete removes.
3. **Study context in prompts.** `study_context.py` builds each level's sections, and `prompting.py` and `routing.py` use them.
   - *Done when:* prompting tests show the right sections at each level (loose, subject, module), and nothing extra for loose chats.
4. **UI.** Add the sidebar tree, subject and module pages, the syllabus editor (without drafting), the breadcrumb, "Move to…", and the delete warning.
   - *Done when:* you can create *Physics › Dark matter assignment*, write a syllabus, move your existing chat into it, and a question outside the syllabus gets pointed back to scope.
5. **Draft a syllabus from a description** (optional). Add the endpoint using the router model with JSON output, validated like the router's, and a "Draft from description" button that fills the editor for you to review.
   - *Done when:* pasting a real module outline produces an editable draft, and bad model output shows an error instead of saving junk.

**Part B: notes and search (RAG)**

6. **Notes upload.** Add the `notes` table (included in the `contains` counts from here on), upload/list/delete for `.md`/`.txt` at any level (size-limited, UTF-8), and notes lists on the subject and module pages. No search yet.
7. **Chunking.** A pure function with tests for headings, long paragraphs, code blocks and empty files.
8. **Embeddings.** Add `llm.embed()` (Ollama `all-minilm` via LiteLLM) and `note_chunks` with float32 blobs, embedded on upload. A deterministic fake keeps tests offline.
9. **Search and prompt injection.** NumPy top-k over the chat's scope (module → subject → global), with the cut-off, a notes section in the prompt, and `sources` on replies.
   - *Done when:* in a module with a note on pointers, asking about pointers retrieves it, and the reply names it.
10. **Sources in the UI, and a retrieval check.** Show the "From your notes" line. Add a script with about 15 questions whose right note is known, reporting how often it's in the top 5. That hit rate is the baseline for milestone 3's C++ search.
11. **Docs.** Update the README (features, diagram, screenshot) and this file's status.

## Out of scope for this milestone

Progress tracking per syllabus topic (milestone 3, which this schema is designed for), quizzes graded against learning outcomes, PDF/DOCX notes, the C++ similarity engine, more than two levels, per-module default models, and sharing or exporting subjects.

## Settled in review

- **Deleting** a subject or module deletes everything inside it, after a warning with exact counts and a "Restructure first" way out (decision 4).
- **Syllabus topics** are a title plus optional learning outcomes. Resources and target dates can be added as columns later if needed.
- **Global notes** exist from the start, searched from every chat.
- **Module focus:** an off-syllabus question gets a brief answer and a pointer to the subject level.
