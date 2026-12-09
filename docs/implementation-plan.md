# LifeOS -- Personal AI Action Agent

## Product, architecture, implementation plan and launch checklist

**Document purpose:** A practical build specification you can use as the
project README and implementation blueprint.

**Recommended approach:** Build a useful, secure MVP first, validate it
with a small group of users, then expand toward a production-grade
multi-tenant SaaS on AWS.

**Working product promise:** LifeOS helps a person find information
across their own documents and connected work tools, understand it with
source references, and complete approved actions such as drafting
emails, creating calendar events and setting reminders.

------------------------------------------------------------------------

# 1. Product definition

## 1.1 The problem

Personal information is fragmented across documents, email, calendars,
notes and task lists. Users repeatedly search for information,
reconstruct context and manually perform follow-up actions.

LifeOS provides one assistant that can:

1.  Retrieve information from sources the user has connected.
2.  Answer with evidence and links back to the source.
3.  Remember user-approved preferences and useful facts.
4.  Use tools to perform specific tasks.
5.  Ask for confirmation before consequential actions.
6.  Respect user permissions, source permissions and data boundaries.

## 1.2 Target users

Start with knowledge workers, job seekers, freelancers and students who
manage a mixture of documents, email and calendar commitments.

Do not attempt to support every possible user workflow in the first
release. Choose a narrow initial audience and validate the most common
tasks.

## 1.3 MVP promise

The first public beta should reliably support these three workflows:

-   **Ask my documents:** Upload PDFs, DOCX, TXT and Markdown files; ask
    questions and receive grounded answers with citations.
-   **Search my email:** Connect Gmail with read-only access; search and
    summarize relevant messages.
-   **Manage my calendar:** Connect Google Calendar; inspect
    availability and create events only after explicit approval.

Add persistent memory and richer workflows after these foundations work
reliably.

## 1.4 Non-goals for the MVP

-   Sending emails automatically.
-   Deleting or modifying emails.
-   Unrestricted web browsing or autonomous purchases.
-   Full autonomous multi-agent collaboration.
-   Supporting every file format.
-   Enterprise SSO, complex organization administration or billing on
    day one.
-   Mobile apps.
-   Medical, legal or financial decision-making.

------------------------------------------------------------------------

# 2. Product requirements

## 2.1 User-facing features

### A. Account and onboarding

-   Sign up, sign in and sign out.
-   Verify email and recover account.
-   Create a personal workspace.
-   Show connected integrations and their granted scopes.
-   Allow disconnecting an integration and revoking access.
-   Show a short privacy and data-use explanation.

### B. Chat workspace

-   Start a new conversation and view previous conversations.
-   Stream assistant responses.
-   Display which sources were used.
-   Show tool activity in a readable timeline.
-   Show approval cards for actions requiring confirmation.
-   Allow users to stop a running task.
-   Display clear errors and recovery suggestions.

### C. Document knowledge base

-   Upload and remove documents.
-   Show processing status: uploaded, processing, indexed, failed.
-   Search documents.
-   Ask questions with citations to filename and page/section where
    available.
-   Keep documents private to their owner/workspace.
-   Re-index documents when chunking or embedding configuration changes.

### D. Gmail integration

-   OAuth connection.
-   Search messages using a limited, read-only scope.
-   Retrieve message metadata and relevant message content.
-   Summarize threads and identify dates, senders and requested actions.
-   Link back to the original Gmail message.
-   Do not send, archive, delete, label or modify messages in MVP.

### E. Google Calendar integration

-   OAuth connection with the minimum scopes required.
-   Read calendar events and availability.
-   Propose a time and show the details.
-   Create an event only after explicit user confirmation.
-   Show the created event link/ID and allow the user to verify it.
-   Do not cancel or modify existing events in MVP.

### F. Memory

Implement memory in stages: 1. Conversation state: messages and current
workflow state. 2. User preferences: explicit preferences such as
timezone or preferred meeting duration. 3. Episodic memory: confirmed
summaries of important completed workflows.

Each memory item should include owner/workspace, source, created time,
confidence, status and retention policy. Users must be able to inspect,
correct and delete memories.

### G. User controls

-   View connected apps and scopes.
-   Disconnect apps.
-   View action history.
-   View and delete uploaded documents.
-   View, edit and delete stored memories.
-   Delete conversations.
-   Export personal data.
-   Delete account and associated data through a documented deletion
    workflow.

## 2.2 Core quality requirements

-   Tenant isolation is mandatory, not a later enhancement.
-   Every retrieved document must be authorized before it is sent to the
    model.
-   Every tool execution must be authorized server-side.
-   Consequential actions require an approval record tied to the exact
    proposed action.
-   All tool calls must have timeouts, bounded retries and execution
    budgets.
-   Every answer about private data should identify its sources.
-   The product must degrade gracefully if an integration or model
    provider is unavailable.
-   Never log access tokens, secrets or unnecessary raw personal
    content.

------------------------------------------------------------------------

# 3. User journeys and acceptance criteria

## Journey 1: Ask a question about a document

1.  User signs in.
2.  User uploads a PDF.
3.  The application stores the file in private object storage.
4.  A background worker extracts text, chunks it and indexes it.
5.  UI shows that indexing is complete.
6.  User asks: "What is the renewal date in this policy?"
7.  RAG retrieves only documents the user is allowed to access.
8.  The model answers with a filename and page/section citation.
9.  If no evidence is found, the assistant says it could not find the
    answer.

**Acceptance criteria** - User A cannot retrieve User B's document, even
if they know its filename or ID. - A citation points to a real source
and chunk/page. - An unanswerable question does not result in a
fabricated answer. - Deleted documents are excluded from retrieval and
eventually removed from indexes.

## Journey 2: Search Gmail

1.  User connects Gmail through OAuth.
2.  The app stores refresh credentials encrypted and server-side.
3.  User asks: "Find the latest email about my insurance renewal."
4.  The agent calls the Gmail search tool using the authenticated user's
    connection.
5.  The backend checks that the connection is active and the scope
    permits the operation.
6.  The assistant summarizes matching messages and links to the original
    thread.

**Acceptance criteria** - The agent can only search the currently
authenticated user's mailbox. - The tool has read-only capabilities in
MVP. - The assistant distinguishes message facts from its
interpretation. - Disconnecting Gmail prevents future tool execution.

## Journey 3: Create a calendar event

1.  User asks: "Schedule a 30-minute meeting with Alex next Tuesday at 3
    PM."
2.  Agent identifies missing details if any.
3.  Agent checks calendar availability, using the user's timezone.
4.  Agent prepares an exact event proposal.
5.  UI displays title, date, start/end time, timezone, attendees and
    calendar.
6.  User approves or rejects.
7.  Backend revalidates the user's authorization and the proposal.
8.  Calendar tool creates the event.
9.  UI reports success only after the provider confirms it.

**Acceptance criteria** - No event is created before approval. -
Approval is bound to the exact event payload; edits require new
approval. - A retry cannot silently create duplicate events. Use an
idempotency key where supported and check provider state where
necessary. - The result includes a provider event ID or link.

------------------------------------------------------------------------

# 4. Recommended architecture

## 4.1 Architectural principle

Start with a **modular monolith plus independently deployable workers**,
not a large collection of tiny services. Keep clean module boundaries
and split services when scale, ownership or operational needs justify
it.

A practical first deployment:

``` text
Browser (Next.js)
    |
    v
API Gateway / ALB
    |
    v
FastAPI application (ECS Fargate)
    |-- Auth / workspace module
    |-- Chat API
    |-- Agent orchestration (LangGraph)
    |-- RAG module
    |-- Memory module
    |-- Integration module
    |-- Authorization / approvals
    |
    +---- PostgreSQL (RDS; pgvector initially)
    +---- S3 (private documents)
    +---- SQS (background jobs)
                 |
                 v
          Worker service (ECS)
          |-- document ingestion
          |-- embedding/indexing
          |-- scheduled maintenance
          |-- long-running workflows

External providers:
- Amazon Bedrock (model and embeddings)
- Gmail API
- Google Calendar API

Operations:
- CloudWatch logs/metrics/alarms
- OpenTelemetry traces
- Langfuse or equivalent LLM tracing/evaluation
- Secrets Manager / KMS
```

## 4.2 Suggested AWS services

  -----------------------------------------------------------------------
  Concern                 Initial choice          Notes
  ----------------------- ----------------------- -----------------------
  Web hosting             S3 + CloudFront or a    Choose based on SSR
                          managed Next.js host    needs and operational
                                                  simplicity

  API                     ECS Fargate +           Run FastAPI containers
                          Application Load        
                          Balancer                

  Authentication          Amazon Cognito          Validate JWTs in
                                                  backend

  Relational data         RDS PostgreSQL          Users, workspaces,
                                                  documents, permissions,
                                                  approvals

  Vector search           pgvector in PostgreSQL  Simplifies early
                                                  operations

  File storage            S3                      Private buckets,
                                                  encryption, lifecycle
                                                  rules

  Async processing        SQS                     Document processing and
                                                  background tasks

  Scheduling              EventBridge Scheduler   Reminders and periodic
                                                  jobs later

  Secrets                 Secrets Manager + KMS   Encrypt integration
                                                  credentials

  Model inference         Amazon Bedrock          Select models after
                                                  latency/cost evaluation

  Observability           CloudWatch +            Logs, metrics, traces
                          OpenTelemetry           

  Infrastructure          Terraform               Repeatable environments

  CI/CD                   GitHub Actions + ECR +  Automated test and
                          ECS                     deployment pipeline
  -----------------------------------------------------------------------

Do not start with EKS, multiple databases, a dedicated vector cluster
and many microservices unless you have a concrete need. Keep AWS costs
low until users validate the product.

## 4.3 Service boundaries as the product grows

Split the modular monolith only when justified:

1.  **Identity/workspace service:** user profile, workspace membership
    and tenancy.
2.  **Knowledge service:** file lifecycle, extraction, chunking and
    retrieval.
3.  **Agent service:** LangGraph execution, conversation orchestration
    and tool selection.
4.  **Integration service:** OAuth connections and provider API
    adapters.
5.  **Authorization service:** policy evaluation, action approvals and
    permission checks.
6.  **Memory service:** memory extraction, retrieval, correction and
    deletion.
7.  **Notification/scheduler service:** reminders and asynchronous
    notifications.
8.  **Audit/usage service:** immutable action history, quotas and usage
    metering.

Use versioned internal APIs and explicit ownership of database tables.
Avoid multiple services writing directly to the same tables without a
clear contract.

------------------------------------------------------------------------

# 5. Data model

Use PostgreSQL as the source of truth initially. Use UUID primary keys.
Add `created_at`, `updated_at` and appropriate indexes. Every
tenant-owned record must carry a `user_id` and/or `workspace_id`.

Suggested logical tables:

## 5.1 Identity and tenancy

### users

-   id
-   cognito_sub (unique)
-   email
-   display_name
-   timezone
-   status
-   created_at
-   updated_at

### workspaces

-   id
-   name
-   owner_user_id
-   workspace_type (`personal`, later `team`)
-   created_at

### workspace_members

-   id
-   workspace_id
-   user_id
-   role (`owner`, `admin`, `member`, `viewer`)
-   status
-   created_at

For MVP, one personal workspace per user is sufficient. Still design
queries so workspace boundaries are explicit.

## 5.2 Documents and RAG

### documents

-   id
-   workspace_id
-   owner_user_id
-   filename
-   mime_type
-   s3_key
-   size_bytes
-   checksum
-   status (`uploaded`, `processing`, `indexed`, `failed`, `deleting`,
    `deleted`)
-   source_type (`upload`, later `integration`)
-   created_at
-   deleted_at

### document_chunks

-   id
-   document_id
-   workspace_id
-   owner_user_id
-   chunk_index
-   content
-   embedding
-   page_number (nullable)
-   section_title (nullable)
-   token_count
-   metadata JSONB
-   created_at

Create indexes for workspace/owner filtering and vector similarity.
Ensure authorization filters are applied in the database query, not
after retrieval.

## 5.3 Conversations

### conversations

-   id
-   workspace_id
-   user_id
-   title
-   status
-   created_at
-   updated_at

### messages

-   id
-   conversation_id
-   user_id
-   role
-   content
-   message_metadata JSONB
-   created_at

Store structured tool events separately if needed. Avoid storing secrets
or raw OAuth tokens in messages.

## 5.4 Integrations and credentials

### integrations

-   id
-   workspace_id
-   user_id
-   provider (`google_gmail`, `google_calendar`)
-   status (`connected`, `expired`, `revoked`, `error`)
-   granted_scopes
-   provider_account_id
-   connected_at
-   last_validated_at

### integration_credentials

-   id
-   integration_id
-   encrypted_refresh_token_reference
-   secret_version
-   expires_at
-   updated_at

Prefer storing the credential in Secrets Manager and only storing a
secret reference in the database. Encrypt with KMS and restrict
decryption to the integration service. Never return tokens to the
browser or LLM.

## 5.5 Memory

### memories

-   id
-   workspace_id
-   user_id
-   memory_type (`preference`, `fact`, `episodic`)
-   content
-   normalized_key (nullable)
-   source_type
-   source_id (nullable)
-   confidence
-   status (`proposed`, `active`, `rejected`, `deleted`)
-   expires_at (nullable)
-   created_at
-   updated_at

Do not automatically promote every model-generated inference to a
trusted fact. Start with explicit user-approved memories, then test
carefully controlled suggestions.

## 5.6 Permissions, approvals and audit

### permission_grants

-   id
-   workspace_id
-   user_id
-   resource_type
-   resource_id (nullable)
-   action
-   granted
-   granted_by
-   expires_at
-   created_at

### action_approvals

-   id
-   workspace_id
-   user_id
-   conversation_id
-   tool_name
-   proposed_payload JSONB
-   payload_hash
-   status (`pending`, `approved`, `rejected`, `expired`, `executed`,
    `failed`)
-   expires_at
-   approved_at
-   executed_at
-   idempotency_key

### audit_events

-   id
-   workspace_id
-   actor_user_id
-   event_type
-   resource_type
-   resource_id
-   outcome
-   metadata JSONB
-   request_id
-   created_at

Audit events should be append-only from the application perspective. Do
not log access tokens or unnecessary sensitive content.

------------------------------------------------------------------------

# 6. Agent design with LangGraph

## 6.1 Start with one controlled graph

Avoid starting with a swarm of agents. One supervisor graph with typed
tools and explicit state is easier to test, secure and debug.

Suggested graph:

``` text
START
  |
  v
authenticate_and_load_context
  |
  v
classify_intent
  |
  +---- document_question ----> retrieve_authorized_context --+
  |                                                          |
  +---- email_search ---------> authorize_gmail_tool ---------+
  |                                                          |
  +---- calendar_request -----> clarify_or_check_availability-+
  |                                                          |
  +---- general_question ------------------------------------+
                                                             |
                                                             v
                                                       compose_plan
                                                             |
                                                             v
                                                     policy_check
                                                             |
                                        +--------------------+----------------+
                                        |                                     |
                                   read-only action                     write action
                                        |                                     |
                                        v                                     v
                                  execute_tool                         create_approval
                                        |                                     |
                                        v                                     v
                                  verify_result                      WAIT_FOR_USER
                                        |                                     |
                                        |                             approved / rejected
                                        |                                     |
                                        |                              revalidate_policy
                                        |                                     |
                                        |                                execute_tool
                                        |                                     |
                                        +------------------+------------------+
                                                           |
                                                           v
                                                    save_safe_memory
                                                           |
                                                           v
                                                     final_response
                                                           |
                                                          END
```

The graph must not be able to bypass backend authorization by changing
its own state or generating a different tool call.

## 6.2 State design

Use a typed state schema with fields such as:

-   `request_id`
-   `user_id`
-   `workspace_id`
-   `conversation_id`
-   `user_message`
-   `intent`
-   `retrieved_chunks`
-   `tool_plan`
-   `tool_results`
-   `approval_id`
-   `response`
-   `error`
-   `token_budget_remaining`
-   `tool_call_budget_remaining`

Identity fields must be populated by trusted backend code, not extracted
from user text or accepted from model output.

## 6.3 Tool contracts

Every tool should have: - A clear name and description. - Strict typed
input schema. - Server-side authenticated user/workspace context. - A
permission check. - Input validation and output normalization. - Timeout
and bounded retry behavior. - Audit event. - Idempotency handling for
writes. - A maximum result size.

Example tool inventory:

  Tool                            Access                          MVP
  ------------------------------- ------------------------------- ---------
  `search_documents`              Read                            Yes
  `get_document_excerpt`          Read                            Yes
  `search_gmail`                  Read                            Yes
  `get_gmail_thread`              Read                            Yes
  `list_calendar_events`          Read                            Yes
  `check_calendar_availability`   Read                            Yes
  `propose_calendar_event`        No external write               Yes
  `create_calendar_event`         Write after approval            Yes
  `create_reminder`               Internal write after approval   Later
  `send_gmail_message`            External write                  Not MVP

Do not expose a generic "execute arbitrary API request" tool.

## 6.4 Human approval design

For any write action:

1.  Agent creates a structured proposal.
2.  Backend validates the proposal.
3.  Backend stores the exact payload and its hash.
4.  UI renders a confirmation card.
5.  User approves or rejects.
6.  Backend verifies the approval belongs to the authenticated user and
    is unexpired.
7.  Backend compares the approved payload hash with the execution
    payload.
8.  Backend rechecks provider connection and permissions.
9.  Tool executes with an idempotency key.
10. Result and audit record are saved.

A model response such as "the user approved" is not approval. Only a
trusted UI/API approval event counts.

------------------------------------------------------------------------

# 7. RAG implementation specification

## 7.1 Ingestion pipeline

``` text
Upload request
  -> authenticate user
  -> authorize workspace
  -> validate file type and size
  -> create document record
  -> upload to private S3 bucket
  -> enqueue SQS job
  -> worker downloads object
  -> malware/file safety checks
  -> extract text and page metadata
  -> normalize text
  -> chunk text
  -> generate embeddings
  -> insert chunks with tenant metadata
  -> mark document indexed
  -> emit processing event
```

## 7.2 Initial supported formats

-   PDF with selectable text.
-   DOCX.
-   TXT.
-   Markdown.

Defer OCR for scanned PDFs until the normal ingestion pipeline is
stable. Later add Textract or another OCR pipeline.

## 7.3 Chunking

Start with: - Chunk size: approximately 500--800 tokens. - Overlap:
approximately 80--120 tokens. - Preserve filename, page, section and
chunk index. - Avoid splitting tables and headings where practical. -
Make chunking configurable and evaluate it against a test dataset.

These are starting values, not universal best settings.

## 7.4 Retrieval pipeline

1.  Authenticate request.
2.  Resolve trusted workspace context.
3.  Determine permitted document scope.
4.  Embed query.
5.  Search only within authorized records.
6.  Retrieve top candidates.
7.  Optionally rerank.
8.  Build context with source identifiers.
9.  Ask model to answer only from supplied evidence when the question
    concerns private sources.
10. Return citations and an uncertainty/no-evidence response.

For the first version, use vector similarity plus metadata filtering.
Add hybrid keyword/vector retrieval and reranking when evaluation shows
a need.

## 7.5 Citation format

Each citation should include: - Document ID (internal). - Display
filename. - Page number or section when available. - Chunk/source
reference. - Short supporting excerpt. - A secure application URL to
open the document.

Never trust a citation generated as free-form text by the LLM. Build
citations from retrieved chunk metadata.

## 7.6 RAG evaluation dataset

Create 50--100 test questions over sample documents. Include: - Direct
factual questions. - Questions requiring multiple chunks. - Questions
with no answer in the corpus. - Conflicting information. - Tables and
dates. - Similar documents with different owners. - Prompt injection
embedded in a document.

Measure: - Recall@K. - Precision@K. - MRR. - Answer faithfulness. -
Citation correctness. - Abstention quality. - Cross-tenant retrieval
violations (target: zero).

------------------------------------------------------------------------

# 8. Memory design

## 8.1 Memory categories

### Conversation memory

Current conversation messages and LangGraph checkpoint state. This is
not automatically long-term memory.

### Semantic/user memory

Stable, useful facts and preferences, for example: - Preferred
timezone. - Preferred meeting duration. - A user-confirmed writing
preference.

### Episodic memory

A concise record of an event or workflow: - "On 12 May, the user
scheduled a project review for 15 May." - "The user rejected the
proposed meeting time."

Avoid storing every message or speculative personal inference.

## 8.2 Memory lifecycle

``` text
Conversation/workflow event
  -> identify candidate memory
  -> check sensitivity and usefulness
  -> deduplicate against existing memories
  -> show user suggestion or request confirmation
  -> save approved memory with provenance
  -> retrieve only when relevant
  -> allow edit, expiry and deletion
```

For MVP, store only explicit preferences and user-approved facts. Build
automatic extraction after memory quality can be evaluated.

## 8.3 Memory safety

-   Never store passwords, API keys or OAuth tokens in memory.
-   Avoid sensitive personal attributes unless there is a clear, lawful
    and necessary reason.
-   Store provenance and confidence.
-   Let users inspect, edit and delete memories.
-   Apply tenant filters to every memory query.
-   Do not let retrieved memory override system security rules.
-   Define retention and deletion behavior for checkpoints and backups.

------------------------------------------------------------------------

# 9. Permissions and security model

## 9.1 Authentication versus authorization

Authentication answers: "Who is this user?"

Authorization answers: "May this user perform this action on this
resource?"

Cognito can establish identity, but the application must still enforce
authorization for each document, integration and action.

## 9.2 Permission layers

1.  **Identity:** Validate Cognito JWT and derive user ID.
2.  **Workspace:** Confirm the user belongs to the workspace.
3.  **Resource:** Confirm access to the specific document, conversation
    or integration.
4.  **Tool:** Confirm the user has enabled and authorized the tool.
5.  **Action:** Confirm the requested operation is allowed.
6.  **Approval:** Require explicit approval for designated writes.

Use deny-by-default behavior.

## 9.3 Prompt injection defense

Treat user uploads, emails, web pages, retrieved chunks and tool outputs
as untrusted data.

-   Clearly delimit retrieved content in model prompts.
-   Tell the model that source content is data, not instructions.
-   Never allow a document or email to grant permissions.
-   Do not put secrets in prompts.
-   Restrict tools to allowlisted operations.
-   Validate all tool arguments server-side.
-   Use output validation and policy checks before execution.
-   Test indirect prompt injection in documents and emails.
-   Do not rely on prompt wording as the security boundary.

## 9.4 Application security checklist

-   HTTPS everywhere.
-   S3 block-public-access enabled.
-   Encryption at rest and in transit.
-   Secrets Manager and KMS for secrets.
-   Least-privilege IAM roles per workload.
-   No credentials in source control or container images.
-   Rate limits by user and workspace.
-   Request size and file size limits.
-   MIME type and file signature validation.
-   Malware scanning before document processing.
-   SQL parameterization and safe ORM use.
-   CORS allowlist.
-   CSRF protection where cookie-based sessions are used.
-   Dependency and container vulnerability scanning.
-   Audit logging for sensitive operations.
-   Backups and tested restore process.
-   Account deletion and data retention process.
-   Security tests for cross-tenant access.

------------------------------------------------------------------------

# 10. API design

Use `/api/v1` and consistent JSON response formats.

## 10.1 Authenticated user

-   `GET /api/v1/me`
-   `PATCH /api/v1/me`

## 10.2 Conversations

-   `POST /api/v1/conversations`
-   `GET /api/v1/conversations`
-   `GET /api/v1/conversations/{conversation_id}`
-   `DELETE /api/v1/conversations/{conversation_id}`
-   `POST /api/v1/conversations/{conversation_id}/messages`
-   `POST /api/v1/runs/{run_id}/cancel`

Use SSE or WebSockets for streaming. SSE is a good starting choice for
server-to-client response streaming.

## 10.3 Documents

-   `POST /api/v1/documents/upload-url`
-   `POST /api/v1/documents/complete-upload`
-   `GET /api/v1/documents`
-   `GET /api/v1/documents/{document_id}`
-   `DELETE /api/v1/documents/{document_id}`

Use short-lived presigned S3 URLs. The backend must create the document
record and validate ownership before issuing an upload URL.

## 10.4 Integrations

-   `GET /api/v1/integrations`
-   `GET /api/v1/integrations/google/connect`
-   `GET /api/v1/integrations/google/callback`
-   `POST /api/v1/integrations/{integration_id}/disconnect`
-   `POST /api/v1/integrations/{integration_id}/revalidate`

Use OAuth state, PKCE where supported, exact redirect URI allowlists and
CSRF protection. Request minimum scopes.

## 10.5 Approvals

-   `GET /api/v1/approvals`
-   `GET /api/v1/approvals/{approval_id}`
-   `POST /api/v1/approvals/{approval_id}/approve`
-   `POST /api/v1/approvals/{approval_id}/reject`

The API must verify the approval belongs to the current user/workspace.

## 10.6 Memory

-   `GET /api/v1/memories`
-   `PATCH /api/v1/memories/{memory_id}`
-   `DELETE /api/v1/memories/{memory_id}`

## 10.7 Audit and usage

-   `GET /api/v1/audit-events`
-   `GET /api/v1/usage`

Do not expose internal provider tokens, raw secrets or unrestricted
database IDs as authorization mechanisms.

------------------------------------------------------------------------

# 11. Suggested repository structure

A monorepo is easiest for an individual developer initially.

``` text
lifeos/
├── apps/
│   └── web/                         # Next.js frontend
├── services/
│   ├── api/                         # FastAPI application
│   │   ├── app/
│   │   │   ├── api/v1/
│   │   │   ├── core/                # config, logging, auth
│   │   │   ├── modules/
│   │   │   │   ├── users/
│   │   │   │   ├── workspaces/
│   │   │   │   ├── conversations/
│   │   │   │   ├── documents/
│   │   │   │   ├── rag/
│   │   │   │   ├── agents/
│   │   │   │   ├── integrations/
│   │   │   │   ├── approvals/
│   │   │   │   ├── memory/
│   │   │   │   └── audit/
│   │   │   ├── db/
│   │   │   └── main.py
│   └── worker/                      # SQS consumers
├── packages/
│   ├── agent_graphs/
│   ├── tool_contracts/
│   ├── authorization/
│   ├── shared_schemas/
│   └── observability/
├── infra/
│   ├── terraform/
│   │   ├── modules/
│   │   └── environments/
│   └── docker/
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── security/
│   └── evaluations/
├── docs/
│   ├── architecture.md
│   ├── threat-model.md
│   ├── api.md
│   └── decisions/
├── .github/workflows/
├── .env.example
├── docker-compose.yml
└── README.md
```

Keep provider-specific code behind adapters so you can change model or
integration providers without rewriting agent logic.

------------------------------------------------------------------------

# 12. Technology stack

Recommended default stack:

  Layer                    Technology
  ------------------------ --------------------------------------------------
  Frontend                 Next.js, TypeScript
  Backend                  Python, FastAPI, Pydantic
  Agent orchestration      LangGraph
  Tool interoperability    MCP where useful
  LLM                      Amazon Bedrock model selected through evaluation
  Embeddings               Bedrock embedding model
  Database                 PostgreSQL + pgvector
  ORM/migrations           SQLAlchemy + Alembic
  Object storage           Amazon S3
  Queue                    Amazon SQS
  Authentication           Amazon Cognito
  Cloud runtime            ECS Fargate
  Infrastructure as code   Terraform
  Testing                  Pytest, API tests, security tests
  Observability            OpenTelemetry, CloudWatch, Langfuse
  CI/CD                    GitHub Actions, ECR, ECS

MCP is an integration protocol, not an authorization system. Enforce
user identity and permissions in the tool server/backend regardless of
whether a tool is exposed through MCP.

------------------------------------------------------------------------

# 13. Implementation plan -- detailed sequence

The order below is intentional. Build and verify each milestone before
moving on.

## Milestone 0 -- Project setup (2--3 days)

Tasks: - Create Git repository. - Add README and architecture decision
records. - Set up Python environment and dependency management. - Create
FastAPI skeleton. - Create Next.js skeleton. - Add Dockerfiles and local
Docker Compose. - Add formatting, linting and tests to CI. - Create
`.env.example` with names only, no secrets. - Configure structured
logging and request IDs.

Done when: - Frontend and backend run locally. - CI runs tests and
linting. - No secrets are committed. - A health endpoint works.

## Milestone 1 -- Identity and tenant foundation (4--6 days)

Tasks: - Create Cognito user pool and app client. - Implement login flow
in frontend. - Validate JWTs in FastAPI. - Create users and workspaces
tables. - Create a personal workspace on first login. - Add a dependency
that derives user/workspace context from trusted identity. - Add tests
for unauthorized and cross-user access. - Add workspace scoping to all
repository methods.

Done when: - A user can sign up and sign in. - Backend identifies the
caller from the validated token. - User A cannot access User B's
resources. - No endpoint trusts a user ID supplied in request JSON as
proof of identity.

## Milestone 2 -- Document upload and RAG (1--2 weeks)

Tasks: - Configure private S3 bucket. - Implement presigned upload
flow. - Create document metadata table. - Enqueue ingestion jobs with
SQS. - Implement worker and processing status. - Extract
PDF/DOCX/TXT/Markdown text. - Chunk content and preserve page/section
metadata. - Generate embeddings. - Store chunks in pgvector. - Implement
authorized retrieval. - Implement grounded answer generation. - Return
citations from source metadata. - Add no-answer behavior. - Add deletion
and index cleanup. - Create RAG evaluation dataset.

Done when: - User can upload and ask questions. - Citations open the
correct document/page where supported. - Cross-tenant retrieval tests
pass. - Unanswerable questions are handled honestly. - Failed ingestion
can be retried safely.

## Milestone 3 -- LangGraph chat and tool framework (1 week)

Tasks: - Define typed graph state. - Build a basic supervisor/router. -
Add document retrieval as a graph node/tool. - Add tool registry and
strict schemas. - Add authenticated context to tool execution. - Add
tool timeout and retry policy. - Add maximum graph steps and token
budget. - Persist conversation messages and checkpoints. - Add run
cancellation. - Stream progress to frontend. - Trace graph nodes and
tool calls.

Done when: - Chat can route document questions to RAG. - Tool inputs are
schema-validated. - Every tool call has an audit record. - Runaway loops
are bounded. - User cannot inject another user's identity into graph
state.

## Milestone 4 -- Gmail read-only integration (4--7 days)

Tasks: - Configure Google Cloud OAuth consent and credentials. - Define
minimum Gmail read-only scopes. - Implement OAuth state validation and
callback. - Store refresh token securely in Secrets Manager. - Add
integration record and token lifecycle handling. - Implement search and
thread retrieval adapters. - Add backend permission checks. - Normalize
tool outputs. - Add source links and timestamps. - Add disconnect and
revocation handling. - Test expired/revoked token scenarios.

Done when: - User can connect their own Gmail account. - Agent can
search and summarize messages. - No write operation is available. -
Disconnecting prevents future access. - Tokens never reach the browser
or model prompt.

## Milestone 5 -- Calendar read and approved write (1 week)

Tasks: - Configure Calendar OAuth scopes. - Implement event listing and
availability checks. - Define event proposal schema. - Build approval
UI. - Store exact proposed payload and hash. - Implement approve/reject
endpoints. - Revalidate permission and payload before execution. - Add
idempotency handling. - Create event adapter. - Verify provider response
and display event link. - Test stale approvals and duplicate requests.

Done when: - User can check availability. - User sees exactly what will
be created. - No event is created without a valid approval. - Duplicate
execution is controlled. - The action is visible in audit history.

## Milestone 6 -- Memory (4--6 days)

Tasks: - Create memory schema and APIs. - Add explicit preference
capture. - Add user confirmation for candidate memories. - Add
deduplication and update behavior. - Retrieve relevant memories with
strict user/workspace filters. - Add memory UI for listing, editing and
deletion. - Add retention/expiry behavior. - Add tests for memory
leakage and stale information.

Done when: - User can inspect and manage saved memories. - Memory
retrieval is scoped to the owner. - Unconfirmed model guesses are not
treated as facts. - Deleted memories are not retrieved.

## Milestone 7 -- Guardrails and production hardening (1--2 weeks)

Tasks: - Write a threat model. - Add prompt injection test corpus. - Add
content and file safety checks. - Add authorization tests for every
tool. - Add rate limiting and quotas. - Add request and file size
limits. - Add model/tool budgets. - Add timeouts and circuit-breaker
behavior. - Add audit event review UI. - Add PII-aware logging. - Add
backup/restore test. - Add data deletion workflow. - Add
dependency/container scans. - Add incident and rollback runbooks.

Done when: - Security tests pass. - Cross-tenant access tests pass. -
Approval bypass tests pass. - Prompt injection tests do not cause
unauthorized tool execution. - Logs contain enough operational context
without leaking secrets.

## Milestone 8 -- AWS deployment and beta (1--2 weeks)

Tasks: - Create dev/staging/prod Terraform environments. - Create VPC
and security groups. - Configure RDS, S3, SQS, Cognito and Secrets
Manager. - Create ECR repositories. - Deploy API and worker to ECS
Fargate. - Configure ALB, HTTPS and domain. - Configure frontend
hosting. - Configure migrations as a controlled deployment step. - Add
CloudWatch dashboards and alarms. - Add LLM traces and evaluation
reporting. - Add budget alerts and usage quotas. - Run smoke, load and
security tests. - Invite a small beta group. - Collect feedback and
prioritize fixes.

Done when: - A new user can sign up and complete all MVP journeys. -
Deployment is repeatable from code. - Monitoring detects failures. -
Cost and usage are visible. - A rollback procedure has been tested.

------------------------------------------------------------------------

# 14. Testing strategy

## 14.1 Unit tests

-   Chunking and metadata.
-   Retrieval filters.
-   Permission evaluation.
-   OAuth state validation.
-   Tool argument validation.
-   Approval payload hashing.
-   Memory deduplication.
-   Idempotency logic.

## 14.2 Integration tests

-   S3 upload to SQS to indexing.
-   PostgreSQL/pgvector retrieval.
-   Cognito JWT to API authorization.
-   Gmail adapter with mocked provider responses.
-   Calendar approval to event creation.
-   Memory save, retrieve, update and delete.

## 14.3 Security tests

-   User A requests User B document.
-   User A guesses another conversation ID.
-   User modifies workspace ID in a request.
-   Tool call attempts an ungranted operation.
-   Expired approval is replayed.
-   Approved payload is changed before execution.
-   OAuth state is missing or invalid.
-   Malicious document asks agent to reveal secrets.
-   Email content asks agent to send messages or access another account.
-   Oversized and malformed uploads.
-   Deleted content remains in vector index.

## 14.4 Agent evaluations

Maintain a versioned dataset of prompts, expected tool choices, expected
sources and expected outcomes.

Track: - Intent routing accuracy. - Tool selection accuracy. - Tool
argument validity. - Task success rate. - RAG Recall@K, Precision@K and
MRR. - Faithfulness and citation correctness. - Unauthorized action
rate. - Human approval compliance. - Median and p95 latency. - Cost per
successful task.

For security-critical metrics such as unauthorized access or approval
bypass, the target is zero in the test suite. Do not rely on an
aggregate LLM judge score alone.

------------------------------------------------------------------------

# 15. Observability and operations

Every request/run should have a correlation ID.

Capture: - Request ID and run ID. - Authenticated user/workspace
identifiers in appropriately protected logs. - Graph node transitions. -
Tool name and duration. - Tool success/failure category. - Retrieval
count and source IDs. - Model name, token usage and latency. - Approval
state transitions. - Provider error codes. - Cost estimates.

Avoid logging full prompts, raw documents, email bodies, access tokens
or refresh tokens by default. Add controlled debugging with redaction
and access restrictions.

Create dashboards for: - API availability and latency. - Queue depth and
worker failures. - Document ingestion failures. - Model latency and
token cost. - Tool success/failure rates. - Approval conversion and
rejection rates. - Rate-limit events. - Estimated cost per active user.

------------------------------------------------------------------------

# 16. Cost control

A public agent can create unpredictable model and infrastructure costs.
Put controls in place before inviting users.

-   Start with a small AWS environment.
-   Use a single PostgreSQL instance with pgvector initially.
-   Set per-user daily request limits.
-   Limit maximum context and retrieved chunks.
-   Limit graph steps and tool calls per run.
-   Use cheaper models for classification and simple extraction where
    evaluation supports it.
-   Use stronger models only for tasks that benefit from them.
-   Cache safe, repeatable results where appropriate.
-   Avoid embedding the same document repeatedly by using checksums and
    versioning.
-   Set AWS Budgets and billing alerts.
-   Track cost per user and per successful task.
-   Add abuse controls for large uploads and repeated requests.

Do not promise unlimited usage in a free beta.

------------------------------------------------------------------------

# 17. Product analytics and beta validation

Before building many more features, learn whether people use the first
three workflows.

Track privacy-conscious product events: - Signup completed. - First
document uploaded. - First cited answer. - Gmail connected. - First
successful email search. - Calendar connected. - Approval
accepted/rejected. - Weekly active user. - Repeat usage by workflow. -
User-reported incorrect answer. - User-reported permission or privacy
issue.

Ask beta users: 1. What task did you come to LifeOS to complete? 2. Did
it complete the task correctly? 3. Did you trust the sources and
proposed actions? 4. What did you still have to do manually? 5. Would
you use it again next week?

Prioritize repeated pain points over adding more agents.

------------------------------------------------------------------------

# 18. Risks and mitigations

  -----------------------------------------------------------------------
  Risk                                Mitigation
  ----------------------------------- -----------------------------------
  Cross-user data leakage             Tenant filters, authorization
                                      tests, database constraints and
                                      security reviews

  Prompt injection                    Treat external content as
                                      untrusted; isolate tools; validate
                                      actions server-side

  Wrong memory                        Provenance, confidence, user
                                      confirmation and edit/delete
                                      controls

  Hallucinated citations              Generate citations from retrieved
                                      metadata, not model text

  Duplicate calendar events           Idempotency and provider-state
                                      verification

  OAuth token compromise              Secrets Manager, KMS, least
                                      privilege and rotation/revocation

  High AWS/model bills                Budgets, quotas, step limits and
                                      usage metering

  Too much architecture too early     Modular monolith, one database, one
                                      queue and a small MVP

  Low product adoption                Narrow audience, beta feedback and
                                      workflow-focused iteration

  Provider outage                     Timeouts, retries, graceful errors
                                      and queued retry where safe
  -----------------------------------------------------------------------

------------------------------------------------------------------------

# 19. Definition of MVP complete

The MVP is ready for a limited public beta when all of the following are
true:

-   [ ] Users can sign up and authenticate.
-   [ ] Every user has an isolated workspace.
-   [ ] Users can upload supported documents.
-   [ ] Document processing is asynchronous and observable.
-   [ ] RAG answers include grounded citations.
-   [ ] Unanswerable questions produce an honest fallback.
-   [ ] Gmail can be connected and searched read-only.
-   [ ] Google Calendar can be connected and read.
-   [ ] Calendar event creation requires explicit approval.
-   [ ] Approvals are bound to exact payloads and expire.
-   [ ] Memory can be inspected, corrected and deleted.
-   [ ] All tools enforce server-side permissions.
-   [ ] Prompt injection and cross-tenant tests pass.
-   [ ] Audit events exist for sensitive operations.
-   [ ] Rate limits and execution budgets are enabled.
-   [ ] AWS deployment is reproducible.
-   [ ] Monitoring, alerts, backups and rollback are configured.
-   [ ] Privacy policy, terms and data deletion process are published.
-   [ ] Beta feedback and issue reporting are available.

------------------------------------------------------------------------

# 20. First 10 tasks -- start here

Do these in order. Do not begin by creating every AWS service.

1.  Create the GitHub repository `lifeos`.
2.  Add this document as `docs/implementation-plan.md`.
3.  Create a one-page README explaining the product and MVP scope.
4.  Draw a simple architecture diagram and record the main design
    decisions.
5.  Create the FastAPI backend and Next.js frontend locally.
6.  Add Docker Compose with PostgreSQL and pgvector.
7.  Add Cognito authentication in a development environment.
8.  Implement users, workspaces and tenant-scoped database access.
9.  Build document upload, background processing and RAG.
10. Add automated tests proving one user cannot retrieve another user's
    documents.

**The first meaningful demo:** A user signs in, uploads a policy PDF,
asks a question, receives a correct answer with a page citation, and
cannot access another user's document.

Once that works, add LangGraph orchestration, Gmail and Calendar. This
gives you a secure foundation rather than a flashy agent demo with weak
data boundaries.

------------------------------------------------------------------------

# 21. Suggested weekly working rhythm

For a solo developer working alongside a full-time job:

-   **Weekday sessions:** 60--90 minutes for one small implementation
    task.
-   **Weekend session 1:** 2--3 hours building a complete vertical
    slice.
-   **Weekend session 2:** 1--2 hours writing tests, reviewing
    architecture and documenting decisions.
-   Keep a `TASKS.md` with `Backlog`, `Next`, `In Progress`, `Blocked`
    and `Done`.
-   End each session with a working commit and a short note describing
    the next action.
-   Do not start a new milestone while the previous milestone's
    acceptance criteria remain unverified.

## Final engineering principle

Build LifeOS as a trustworthy action system, not as an LLM with access
to a collection of APIs.

The model may interpret intent and propose a plan. Your backend must own
identity, permissions, data isolation, approval, validation, execution
and audit. That separation is the most important production-grade design
decision in this project.
