# LifeOS: What We Built and Why

Learning checkpoint: 11 December 2026.

This guide explains the foundation we have implemented, not the entire planned product. Read sections 1-9 in order, use section 10 when starting work, and try the questions at the end without looking at the answers.

The full roadmap remains in [implementation-plan.md](implementation-plan.md).

## 1. Where We Are

LifeOS will answer questions about private documents, search Gmail read-only, and create calendar events after approval. Today, we have the local application foundation.

| Area | Implemented so far | Not implemented yet |
|---|---|---|
| Repository | Git history, GitHub remote, architecture decisions | Automated CI checks |
| Backend | FastAPI, typed settings, `/health`, engine lifecycle | `/ready`, authentication, business endpoints |
| Frontend | Next.js page displaying API reachability | Document upload, chat, login, approvals |
| Database | Docker PostgreSQL, pgvector enabled, Python query verified | Application tables, migrations, tenant isolation |
| Testing | Two automated API tests; manual connection and lifecycle checks | Automated database/readiness failure tests |
| Deployment | Local development | AWS deployment and production hardening |

Milestone 0 is still in progress. Dockerfiles for the application services, CI, structured logging, and request IDs remain future work. No LLM, embeddings, Gmail, or Calendar integration is running yet.

Our latest application checkpoint is commit `91f44ff`: `feat: add web health view and PostgreSQL foundation`.

### Current Architecture

```mermaid
flowchart LR
    Browser[Browser] --> Next[Next.js server on Windows]
    Next -->|GET /health| API[FastAPI through Uvicorn on Windows]
    API -->|Startup creates engine object| Engine[SQLAlchemy engine]
    Probe[Manual Python SELECT 1 check] -->|Psycopg over localhost:5432| DB[(PostgreSQL + pgvector in Docker)]
    Engine -. Future /ready query .-> DB
```

The dashed connection is intentional: the application owns an engine, but `/health` does not use it. We verified a real database query separately from Python. Engine creation alone does not establish a database connection.

## 2. Git: Local History and GitHub

Git tracks versions locally. GitHub stores a remote copy of the commits you push.

```text
Edit files -> git add -> git commit -> git push
Working files   Staging    Local history   GitHub
```

| Command | Meaning |
|---|---|
| `git init -b main` | Initialize local history with a branch named main |
| `git status` | Show changes and staging status |
| `git add <path>` | Stage the saved contents of selected files |
| `git commit -m "message"` | Record a local snapshot of staged changes |
| `git remote add origin <url>` | Save a remote address under the nickname origin |
| `git push -u origin main` | Upload commits and establish branch tracking |
| `git push` | Upload subsequent commits using that tracking configuration |

Important lessons:

- Git records saved files on disk, not unsaved editor buffers. Our first ADR was initially committed empty and needed a follow-up commit.
- `git add` does not continuously track later edits. Stage again after making more changes.
- [.gitignore](../.gitignore) excludes private environment files, installed packages, and generated output.
- Ignoring a file does not untrack it if it was already committed. Never assume an ignore rule removes secrets from history.
- [.gitattributes](../.gitattributes) sets predictable line endings, including LF for ordinary text and Linux-facing files.

### Why We Wrote Architecture Decisions

An ADR records **context, decision, and consequences** so we remember why a choice was made.

| Decision | Reason |
|---|---|
| [Modular monolith](decisions/0001-modular-monolith.md) | Keep one API with internal modules rather than many networked services |
| [PostgreSQL and pgvector](decisions/0002-postgres-pgvector.md) | Keep relational records and vectors in one database initially |
| [Backend-owned authorization](decisions/0003-backend-owns-authorization.md) | The model can propose actions but cannot grant permissions |

These are design commitments, not proof that authorization is already implemented. In particular, a document or model response saying "the user approved" must never count as an approval.

## 3. Two Applications, Two Toolchains

| Tool | Job | LifeOS use |
|---|---|---|
| `uv` | Manage Python dependencies and environments | Run backend tools in the correct environment |
| Uvicorn | Run an ASGI web server | Serve the FastAPI application |
| FastAPI | Route HTTP requests and build API responses | Backend operations |
| `npm` | Manage JavaScript dependencies and scripts | Install frontend packages and launch scripts |
| Next.js | React framework with routing, rendering, and builds | LifeOS interface and its server rendering |
| React | Describe UI using components | The page and API status component |
| TypeScript | Add static type checking to JavaScript | Catch frontend type mistakes during development |

`uv run uvicorn ...` launches Uvicorn; uv is not the server. `npm run dev` launches the `dev` script defined in [package.json](../apps/web/package.json), which runs Next.js.

### Dependency Files

| Backend | Frontend | Purpose |
|---|---|---|
| [pyproject.toml](../services/api/pyproject.toml) | [package.json](../apps/web/package.json) | Declare dependencies and project configuration |
| [uv.lock](../services/api/uv.lock) | [package-lock.json](../apps/web/package-lock.json) | Record resolved dependency versions; commit these |
| Local virtual environment | Local node_modules folder | Installed packages; do not commit these |

Lockfiles improve reproducibility; compatible runtimes and install commands still matter.

One launcher can eventually start multiple processes. Today, Compose starts only the database. The frontend and backend still need separate commands.

## 4. FastAPI: Settings, Routes, and the App Factory

Read these files in this order:

1. [config.py](../services/api/app/core/config.py): application and database settings.
2. [health.py](../services/api/app/api/health.py): the endpoint definition.
3. [main.py](../services/api/app/main.py): application assembly and lifecycle.
4. [test_health.py](../services/api/tests/test_health.py): current automated checks.

### Settings

`Settings` inherits from Pydantic's `BaseSettings`. It reads configuration and validates it.

For our current fields, priority is:

```text
Explicit Settings(...) arguments
    > process environment variables
    > dotenv values
    > defaults in the class
```

- `env_file=".env"` resolves relative to the command's working directory. Run backend commands from `services/api`.
- `app_env` accepts only `local`, `dev`, `staging`, or `prod`. `Literal` makes a typo such as `lcoal` fail validation.
- Defaulting to `prod` means documentation is hidden unless local mode is explicitly selected. This does not make an otherwise unsecured application production-ready.
- `db_port` uses `Field` to restrict values to 1-65535.
- `SecretStr` masks the password in normal representations. It is not encryption and does not prevent deliberate disclosure through `get_secret_value()`.
- `get_settings()` uses `lru_cache` to reuse the settings object. Restart the backend after changing its environment configuration.

### Route Registration

In the health module, `@router.get("/health")` associates a GET request with the `health()` function. FastAPI converts its dictionary into JSON:

```json
{"status": "ok"}
```

Importing a router is not enough. `app.include_router(health_router)` registers it on the application. Without registration, `/health` would return 404.

### App Factory

`create_app(settings)` creates and returns a FastAPI application. Accepting settings explicitly allows tests to create local and production configurations separately. The final `app = create_app()` creates the object served by Uvicorn.

`app.main:app` means: import the module `app.main`, then use its object named `app`.

In local mode, `/docs` and `/openapi.json` are available. Outside local mode, we disable the OpenAPI URL, which also disables the automatic documentation pages. Hiding docs is not authentication or authorization.

## 5. Next.js: Displaying the Backend Status

The implementation is in [page.tsx](../apps/web/src/app/page.tsx). The App Router uses this file as the page at `/`.

`.tsx` permits TypeScript and JSX, the HTML-like syntax React uses to describe UI. A component is a function that returns that UI description.

### What Happens on a Page Request

1. The browser requests the LifeOS page from Next.js.
2. The static heading and loading fallback can render without waiting for FastAPI.
3. `ApiStatus` calls `await connection()` to defer its work to request time.
4. `isApiHealthy()` makes a server-side request to `http://127.0.0.1:8000/health`.
5. The response must be successful HTTP and valid JSON with `status` equal to `ok`.
6. The UI displays `API reachable` or `API unavailable`.

This is a Server Component flow. The browser does not directly make the health request to FastAPI, so browser CORS rules do not apply to that server-to-server call.

### The Important Options

- `Promise<boolean>` means the asynchronous function eventually produces true or false.
- `cache: "no-store"` requests fresh data rather than a cached health response.
- `AbortSignal.timeout(3000)` bounds the request with a three-second timeout.
- Parsing JSON as `unknown` makes us check the returned structure before trusting it.
- The catch block turns network failures, timeouts, and invalid JSON into the unavailable state without displaying internal error details.
- `<Suspense fallback={...}>` shows temporary content while the child component waits.

There is no polling. Refresh the browser after starting or stopping FastAPI to request a fresh status.

### The Cache Components Error We Solved

[next.config.ts](../apps/web/next.config.ts) enables `cacheComponents` and `partialPrefetching`. With this configuration, the older `export const dynamic = "force-dynamic"` setting is incompatible.

We removed that export and placed the asynchronous status component inside Suspense. The page itself no longer waits for the API before returning its structure. `connection()` stays outside the helper's catch block so framework request-time control flow is not mistaken for an API failure.

The API URL is still hardcoded for local development. Before containerizing the application services, we need configurable addressing: inside a container, `127.0.0.1` refers to that container, not the Windows host or another service.

## 6. Docker: Running PostgreSQL Separately

Read [docker-compose.yml](../docker-compose.yml) alongside this section.

| Concept | Meaning in this project |
|---|---|
| Image | Packaged PostgreSQL 17 software with pgvector available |
| Container | Running instance of that image |
| Service | Compose's name for a configured component: `db` |
| Network | Communication network created for Compose services |
| Volume | Database storage managed separately from the container |
| Port mapping | Forward a host port to a container port |

`127.0.0.1:5432:5432` exposes host port 5432 on loopback and forwards it to container port 5432. This keeps the database off the host's public network interfaces.

The named volume `postgres_data` is mounted at `/var/lib/postgresql/data`, the data location used by this PostgreSQL 17 image. It preserves data when a container is replaced.

### Environment Configuration Has Two Owners

| Location | Consumer | Variables |
|---|---|---|
| Root private dotenv file | Docker Compose | `POSTGRES_USER`, `POSTGRES_DB`, `POSTGRES_PASSWORD` |
| Backend private dotenv file under services/api | FastAPI Settings | `APP_ENV`, `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` |

The corresponding [root template](../.env.example) and [backend template](../services/api/.env.example) document configuration without real passwords. Do not copy a blank template over an already configured private file.

`${POSTGRES_PASSWORD:?...}` makes Compose reject a missing or empty value. In the healthcheck, `$$` passes a literal dollar sign through Compose so the container shell expands its own variable.

### Startup and Health

`docker compose up -d --wait db` creates and starts the database service in the background, then waits for health. The healthcheck uses `pg_isready` to check whether PostgreSQL is accepting connections.

Container health does not prove the application's password is correct or that an application SQL query works.

### Enabling pgvector

The image includes the extension software, but each database must enable it. We ran:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
SELECT extversion FROM pg_extension WHERE extname = 'vector';
```

The reported extension version was `1.0.0`. No vector table or embedding index exists yet. PostgreSQL remains the relational database; pgvector adds vector types and similarity-search capabilities.

In `docker compose exec db psql -U lifeos -d lifeos -c "SQL"`, `exec` runs a command inside the service, `psql` is the SQL client, `-U` selects the user, `-d` the database, and `-c` the SQL statement.

## 7. Connecting Python to PostgreSQL

Read [engine.py](../services/api/app/db/engine.py).

```text
Application code -> SQLAlchemy engine -> Psycopg driver -> PostgreSQL
```

SQLAlchemy manages connections and provides SQL/ORM APIs. Psycopg implements the PostgreSQL connection protocol. We have not yet defined ORM models or database sessions for business operations.

`build_engine(settings)` rejects a missing or empty password and constructs a URL using `URL.create`. This avoids manually concatenating credentials into a URL and handles special password characters correctly.

### Engine Configuration

| Option | Meaning |
|---|---|
| `pool_size=5` | Pool may retain up to five connections per engine |
| `max_overflow=0` | Do not open extra connections beyond that pool limit |
| `pool_pre_ping=True` | Check reused connections before handing them out |
| `pool_timeout=5` | Bound how long a caller waits for a pool connection |
| `connect_timeout=5` | Driver connection-establishment timeout in seconds |
| `statement_timeout=5000` | PostgreSQL statement timeout in milliseconds |

These are separate limits, not a single five-second deadline for an entire HTTP request. Multiple application processes each have their own pool.

Creating an engine is lazy: connections open when requested. Our manual `SELECT 1` returned `Database result: 1`, proving authentication and SQL execution without requiring application tables.

### The Password Failure We Solved

The backend initially received `password authentication failed for user "lifeos"`. This meant PostgreSQL was reachable but rejected the credentials.

We compared configuration without printing secrets. The root and backend files matched, but the running container's configured password differed. Changing environment configuration does not update the password already stored in a PostgreSQL data volume.

We explicitly changed the stored role password using the interactive psql command `\password lifeos`, entered the password privately, and retried the Python query successfully. A changed file or Compose interpolation can explain configuration differences; we did not prove which caused the original mismatch.

Do not delete a database volume to fix a password mismatch. Do not put passwords into chat, screenshots, SQL command history, or committed templates.

## 8. FastAPI Owns the Engine Lifecycle

The lifespan function in [main.py](../services/api/app/main.py) now manages the engine.

```text
Startup: build engine if password is configured; store on app.state
                         |
                       yield
                         |
              Application serves requests
                         |
Shutdown: finally block disposes the engine pool
```

`@asynccontextmanager` makes the function a context manager: code before `yield` performs setup, and code afterward performs cleanup. `finally` ensures cleanup is attempted when lifespan exits, including exceptional exits.

`application.state.db_engine` makes the shared engine available to future endpoints. If the password is `None`, no engine is created and `/health` can still work. An explicitly empty password is different: engine construction rejects it.

`engine.dispose()` releases idle pooled connections at shutdown. Code that checks out connections must also return them correctly, typically using `with engine.connect()`.

Our engine is synchronous. Future endpoints must avoid blocking the async event loop with synchronous database calls; a regular `def` route is one suitable starting point for a simple readiness probe.

## 9. What We Have Verified

| Check | Evidence and limits |
|---|---|
| Frontend/backend connection | User observed reachable, unavailable, and recovery after starting FastAPI |
| Frontend build | Production build completed successfully |
| PostgreSQL | Container reported healthy and pgvector version query returned a row |
| Python database access | Manual `SELECT 1` returned 1 after password correction |
| FastAPI lifecycle | TestClient context initialized engine, returned `/health` 200, and exited successfully |
| Existing automated suite | Two tests passed; a test-client deprecation warning remains |

The two tests in [test_health.py](../services/api/tests/test_health.py) check the health response and documentation being hidden with explicit production settings. They do not test every environment or prove the default setting independently.

Those tests create TestClient without entering a context manager, so they do not exercise startup/shutdown. Our separate manual check used `with TestClient(app)` to run lifespan. Successful lifespan exit is not an automated assertion that every connection was disposed.

The warning recommends moving from `httpx` to `httpx2` for the installed Starlette TestClient. It did not fail the tests and has not been addressed yet.

### PowerShell Quoting Lesson

PowerShell does not use `\"` as its quote escape. Our nested Python `-c` example broke before the application ran. For multiline Python, use a literal here-string piped to `uv run python -`, as below. Keep the opening and closing markers on their own lines.

## 10. Daily Startup and Verification Guide

These commands are for Windows PowerShell. Start Docker Desktop first. Never paste actual credentials into commands you will share.

### Terminal A: Database

```powershell
cd C:\SRC\Life_OS
docker compose up -d --wait db
docker compose ps
```

The database runs in the background. You can reuse this terminal after startup.

### Terminal B: Backend

```powershell
cd C:\SRC\Life_OS\services\api
uv run uvicorn app.main:app --reload --port 8000
```

Leave it running. Visit http://127.0.0.1:8000/health. Documentation is available at http://127.0.0.1:8000/docs only with `APP_ENV=local`.

### Terminal C: Frontend

```powershell
cd C:\SRC\Life_OS\apps\web
npm run dev
```

Leave it running and open the Local URL it prints, usually http://localhost:3000. Use the actual printed port if 3000 is occupied.

### Separate Terminal: Automated Checks

```powershell
cd C:\SRC\Life_OS\services\api
uv run pytest -q
cd C:\SRC\Life_OS\apps\web
npm run lint
npm run build
```

### Verify a Real Database Query

Run from the backend directory. This closes the connection and disposes the engine even when the query fails. It suppresses raw driver error details in the output.

```powershell
cd C:\SRC\Life_OS\services\api
@'
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from app.core.config import Settings
from app.db.engine import build_engine

engine = build_engine(Settings())
try:
    with engine.connect() as connection:
        print('Database result:', connection.execute(text('SELECT 1')).scalar_one())
except SQLAlchemyError:
    print('Database check failed; inspect configuration and database availability privately.')
    raise SystemExit(1) from None
finally:
    engine.dispose()
'@ | uv run python -
```

### Verify the Application Lifecycle

```powershell
cd C:\SRC\Life_OS\services\api
@'
from fastapi.testclient import TestClient
from app.main import app

with TestClient(app) as client:
    assert app.state.db_engine is not None
    assert client.get('/health').status_code == 200
    print('Engine initialized; health passed')

print('Lifespan exited successfully')
'@ | uv run python -
```

This requires configured backend credentials but does not execute a database query.

### Stop Without Deleting Data

Use Ctrl+C in each application terminal. To stop PostgreSQL:

```powershell
cd C:\SRC\Life_OS
docker compose stop db
```

`docker compose down` removes the service containers and network but retains named volumes by default. **Adding `-v` deletes the named database volume. Do not use it unless data deletion is intentional.**

### Commit a Completed Step

```powershell
cd C:\SRC\Life_OS
git status
git add <specific-paths>
git diff --cached --stat
git diff --cached --check
git commit -m "Describe the completed change"
git push
```

Replace `<specific-paths>` with the actual changed paths. Review the staged contents, not just filenames, to ensure no credentials were added. A clean diff check checks whitespace, not security.

## 11. Troubleshooting by Layer

| Symptom | Likely layer | First check |
|---|---|---|
| Browser cannot open LifeOS | Next.js process or port | Is `npm run dev` running, and is the URL correct? |
| LifeOS says API unavailable | API or server-side request | Open `/health` directly; check FastAPI terminal |
| `/docs` returns 404 but `/health` works | Settings | Is effective `APP_ENV` local? |
| `dynamic` conflicts with Cache Components | Next.js rendering configuration | Keep the Suspense/request-time pattern used in the current page |
| Docker engine pipe not found | Docker Desktop | Start the Linux engine |
| PostgreSQL healthy but login fails | Credentials | Compare intended credentials privately; stored password may differ |
| Python cannot import app | Working directory/import path | Run from `services/api` |
| Python string syntax error from a shell command | PowerShell quoting | Use a literal here-string |
| `/health` works with PostgreSQL stopped | Expected current behavior | `/health` never queries PostgreSQL |

Never conclude that a healthy container proves the entire application is ready. Each layer needs its own check.

## 12. Next Work: Readiness and Tests

The next feature is `GET /ready`. It is not implemented at this checkpoint.

| Endpoint | Intended responsibility | Database unavailable |
|---|---|---|
| Existing `/health` | API process can respond | Still 200 |
| Planned `/ready` | API can query its database | 503 with a generic response |

The readiness implementation should use the shared engine, execute `SELECT 1`, return the connection, and avoid exposing credentials or raw exceptions. Tests should cover success, no engine configured, and database failure. We should also verify the engine lifecycle with automated tests.

After the remaining foundation work, later milestones introduce authentication, tenant-scoped tables and queries, document ingestion, and AI workflows. Similarity search must be constrained by trusted authorization rules in the database query; retrieving everyone's top results and filtering in Python risks exposure and loses relevant permitted results. Our current database has no such isolation implemented yet.

## 13. Check Your Understanding

Try answering these before expanding the answers:

1. Why commit lockfiles but not installed dependency folders?
2. Why do we currently start npm and Uvicorn separately?
3. What happens if the health router is imported but not registered?
4. Does hiding `/docs` protect private data?
5. Which process currently calls FastAPI when the LifeOS page loads?
6. Why does the API status component need Suspense?
7. What preserves PostgreSQL data when its container is replaced?
8. Why can editing the environment password fail to fix authentication?
9. Does constructing the SQLAlchemy engine prove the database is reachable?
10. Why use `with TestClient(app)` for a lifecycle check?
11. Why should `/health` remain successful during a database outage?
12. What is the difference between an architectural rule and implemented protection?

<details>
<summary>Answers</summary>

1. Lockfiles record resolved package versions for repeatable installation. Installed folders are local generated artifacts that can be recreated.
2. They launch different applications and runtimes. A future launcher can manage both, but one command does not mean one process.
3. FastAPI has no registered matching route, so `/health` returns 404.
4. No. Authentication and per-resource authorization must be enforced independently.
5. The Next.js server, not browser JavaScript, makes the health request.
6. The uncached request-time work can wait while the static page and loading fallback render.
7. The named Docker volume holds the data separately from the container.
8. Initialization variables do not update existing database roles; the stored password must be changed deliberately.
9. No. Connections are lazy. A successful connection and query provide evidence of database access.
10. Entering the context runs startup, and leaving it runs shutdown. The current plain TestClient instances do not exercise that lifecycle.
11. It answers whether the API process can respond, not whether dependencies work. A separate readiness check identifies dependency failures.
12. An ADR states what we intend to enforce. Code, tests, and verified behavior must demonstrate that enforcement before we claim it exists.

</details>

## Final Summary

We have a versioned local project, a Next.js health-status interface, a FastAPI application, and PostgreSQL with pgvector in Docker. Python can query the database, and FastAPI manages an engine across its lifecycle. We have not yet connected an HTTP endpoint to that engine, created business tables, or implemented the AI product workflows.

The next learning goal is to turn a successful manual database check into a reliable, tested readiness endpoint.