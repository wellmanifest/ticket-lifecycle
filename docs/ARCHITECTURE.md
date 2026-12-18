# Ticket lifecycle

```dsl
DOCUMENT TICKET_LIFECYCLE
VERSION 4
LANGUAGE EN
MODE STRICT
POLICY "../.governance/manifest.json"
LIFECYCLE_SCHEMA = "wellmanifest.ticket-lifecycle/v1"
REQUEST_GRAMMAR = "ticket-lifecycle.v1.gbnf"
```

## Responsibility

This module owns the lifecycle of one bounded unit of repository work. A ticket
records the requested outcome, non-goals, exact write scope, architecture,
budgets, authorization class, evidence and workflow state. It does not grant
Git transport access, identify a human by inference, contain executable source,
or turn model prose into trusted approval.

It composes with the separately versioned `git-lifecycle` standard through
opaque receipt and evidence references. The adopted
`.governance/manifest.json` and `AGENTS.md` govern this repository. A content
change increments this document's declared version; incompatible request
semantics use a new schema family rather than silently changing `/v1`.

## State machine

```mermaid
stateDiagram-v2
    [*] --> unallocated
    unallocated --> allocated: allocate
    allocated --> planned: plan
    planned --> authorized: authorize
    authorized --> editing: edit
    editing --> validating: validate
    validating --> publication: publish
    publication --> done: trusted integration + close
    allocated --> blocked: block
    planned --> blocked: block
    authorized --> blocked: block
    editing --> blocked: block
    validating --> blocked: block
    publication --> blocked: block
    blocked --> planned: resume
```

```dsl
STATE unallocated
STATE allocated
STATE planned
STATE authorized
STATE editing
STATE validating
STATE publication
STATE done
STATE blocked

TRANSITION unallocated -> allocated WHEN ACTION = allocate
TRANSITION allocated -> planned WHEN ACTION = plan
TRANSITION planned -> authorized WHEN ACTION = authorize
TRANSITION authorized -> editing WHEN ACTION = edit AND ACCEPTED_BASE_SHA_IS_REAL AND SESSION_EXECUTION_AUTHORIZATION
TRANSITION editing -> validating WHEN ACTION = validate
TRANSITION validating -> publication WHEN ACTION = publish
TRANSITION publication -> done WHEN ACTION = close AND TRUSTED_INTEGRATION_RESOLVED AND POST_MERGE_EVIDENCE_RESOLVED
TRANSITION allocated -> blocked WHEN ACTION = block
TRANSITION planned -> blocked WHEN ACTION = block
TRANSITION authorized -> blocked WHEN ACTION = block
TRANSITION editing -> blocked WHEN ACTION = block
TRANSITION validating -> blocked WHEN ACTION = block
TRANSITION publication -> blocked WHEN ACTION = block
TRANSITION blocked -> planned WHEN ACTION = resume
```

The lifecycle state is separate from the ticket's public status fields. The
controller projects it as follows:

| Lifecycle | Ticket status | Workflow state |
| --- | --- | --- |
| allocated, planned | BACKLOG or IN_PROGRESS | ANALYSIS or PLAN |
| authorized, editing | IN_PROGRESS | TOOLS, DELEGATION or EDIT |
| validating | IN_PROGRESS | VALIDATION |
| publication | IN_PROGRESS | PUBLICATION |
| blocked | BLOCKED | BLOCKED |
| done | DONE | DONE |

## Allocation and ownership

Ticket IDs are allocated only by the managed clone-wide allocator after
fetch/prune. The lock and high-water reservation include all linked worktrees
and known local/remote refs. A model never chooses a numeric ID or creates the
directory itself.

One implementation diff resolves to exactly one active ticket. Parallel work
uses distinct manifest workstreams, non-overlapping allowed paths and separate
worktrees. When two worktrees of the same repository are `IN_PROGRESS` at
once, each intent must either keep disjoint `allowedPaths` or list the other
ticket in `conflictsWith`. The adopted `worktree-guard.yaml` checker from
`wellmanifest/new-project` fail-closes undeclared overlap before `edit` /
`validate`. A waiting or blocked ticket releases its write reservation so it
cannot deadlock unrelated progress. A matching active ticket is reused rather
than replaced. See [WORKTREE_GUARD.md](WORKTREE_GUARD.md).

## Plan and bounded intent

Before implementation in the working session, the controller records:

- outcome and explicit non-goals;
- `allowedPaths` and forbidden human-participant paths;
- workstream, dependencies, conflicts and optional integration ticket;
- real `acceptedBaseSha`, target branch, file/component/interface/dependency
  budgets and accepted architecture;
- validation commands bound to acceptance criteria and evidence references.

No placeholder SHA is valid. For a new repository, `git-lifecycle` first
creates the narrow governance-only seed baseline, then the resulting real SHA
becomes `acceptedBaseSha` before the `edit` transition.

The bounded intent does not require a plan-only Git commit. It may be included
in the same atomic changeset as the first material implementation, provided
the controller recorded and validated it before the first implementation write.
This preserves the authority boundary without manufacturing a history-only
commit.

### Acceptance criteria and intake

Each acceptance criterion MUST identify an observable outcome and the conditions
under which it holds. The bounded intent MUST give each criterion a stable
identifier or reference and bind it to a verification method, expected result,
and evidence type. A method MAY be derived from the accepted outcome within the
authorized scope. For a regression, cover the reported failure and any existing
behavior the request requires the change to preserve.

A trusted request MAY express criteria as a checklist, a named outcome section,
or prose. Intake MUST evaluate the content and its authority. For imported
criteria, retain the exact source revision and the source text or reference from
which each criterion was derived. A controller MAY normalize an unambiguous
condition into the bounded intent within the existing authorization. Any new
outcome, scope expansion, or unresolved product choice requires separate
authority under the authorization rules below.

When intake cannot represent an otherwise bounded criterion, record the source
and route the format failure to the intake owner. Reserve owner-input state for
an identified missing decision, unresolved outcome, or required owner
authorization. A missing test environment, unavailable allocator, or rejected
publication proof is a technical dependency with its own owner and evidence.

For example, a request to repair Python cache setup in a managed workflow can
say that a repository without a dependency manifest reaches the governance
check, while a repository with a manifest still uses the cache. Verify both
cases against the exact workflow under its declared runner profile. For an
intent chronology repair, verify that the accepted intent is present in the
tree of the first material commit and that the exact base/head passes the
chronology gate.

## Authorization classes

```dsl
SESSION_EXECUTION_AUTHORIZATION = (
  USER_REQUEST_AUTHORIZES_EXECUTION_OR_AUTONOMOUS_MODE
  AND REQUESTED_OUTCOME_MATCHES_BOUNDED_INTENT
)

SEPARATE_AUTHORITY_REQUIRED = (
  DESTRUCTIVE_ACTION
  OR SECRET_ACCESS
  OR NEW_EXTERNAL_COORDINATION
  OR MATERIAL_OBJECTIVE_EXPANSION
  OR TRUSTED_MERGE
  OR RELEASE_PUBLICATION
)

RULE TICKET-AUTH-001 TYPE REQUIRED
WHEN SESSION_EXECUTION_AUTHORIZATION AND SEPARATE_AUTHORITY_REQUIRED = false
DO ALLOW TRANSITION_WITHIN_RECORDED_SCOPE_WITHOUT_REPEATED_PROMPT
FORBID TREAT_SESSION_AUTHORIZATION_AS_TRUSTED_REVIEW_MERGE_OR_RELEASE
NEXT editing

RULE TICKET-AUTH-002 TYPE FORBIDDEN
WHEN SEPARATE_AUTHORITY_REQUIRED
DO REQUIRE SEPARATE_AUTHORITY_REFERENCE
FORBID DERIVE_AUTHORITY_FROM_SESSION_EXECUTION_AUTHORIZATION
NEXT blocked
```

Session authorization prevents redundant prompts inside a stable, recorded
scope. It is not a trusted review, merge or release authorization. The one
autonomous seed commit is governed by `git-lifecycle`; ordinary commits remain
subject to the publication rules.

## Validation, publication and closure

The required governance gate runs before stack tests. Validation binds the
current diff to intent scope, workstream ownership, accepted base, architecture
and budgets. LLM findings remain advisory; required verdicts are deterministic
and expose stable diagnostic codes.

An implementation ticket remains in `publication` while its PR is open.
Exact-head trusted review and required checks precede merge. The protected
delivery controller then applies `close` in its external lifecycle store and
emits a receipt bound to the merge SHA, ticket and post-merge evidence. An
applied close receipt must release the workstream.

A draft remains eligible for diagnosis, authorized repair, and handoff. For a
blocked draft, record the owner of the blocking dependency, the exact ticket
and base/head, the failed or unavailable check, and the evidence that will
trigger re-evaluation. Apply the protected readiness policy when the blocker
clears. A required check that runs only after promotion remains a merge
prerequisite. Wakeups and bounded retries follow the
[Autonomy standard](https://github.com/wellmanifest/autonomy/blob/main/spec/AUTONOMY_STANDARD.md).

The merge receipt is the terminal source of truth. It must not create a
repository commit, closure branch or closure PR, and it does not require
rewriting `README.md`, `TODO.md`, `project/TICKETS.md`, an agent log or an
artifact registry. Repository ticket files are the reviewed intent snapshot,
not a second mutable lifecycle database. Closing an unmerged full-diff branch
remains forbidden.

## Request and receipt boundary

[`ticket-lifecycle.schema.json`](../standard/ticket-lifecycle.schema.json) defines request,
state and receipt variants. The GBNF emits only canonical transition requests.
It uses opaque `artifact:`, `authorization:`, `decision:` and `receipt:`
references; referenced content is resolved and revalidated by the controller.

A request cannot contain user prose, source paths, shell text, secrets, review
bodies, provider payloads or arbitrary URLs. For `allocate`, the ticket is null
because the managed allocator returns it. Every later request binds the exact
ticket and intent reference.

## Invariants and failure behavior

- `(repositoryRef, idempotencyKey)` is unique; replay with changed content is
  rejected.
- `edit` requires a real accepted base and session authorization.
- `publish` cannot create trusted approval; it stops at a reviewable PR.
- `close` requires resolved trusted integration and post-merge evidence,
  releases the workstream and writes only the external transition receipt.
- `block` preserves evidence and releases workstream/write reservations.
- `resume` revalidates base, scope, dependencies and foreign workspace state.
- Unknown references, state mismatch, scope overlap or missing evidence reject
  before repository mutation and yield a redacted receipt.

## Algorithmic Triage & Tripartite Coordination (semcod/algocode)

Before ticket allocation, raw requirements, human issues, and agent failure logs are processed through the **Tripartite Communication Pipeline** defined by [`wellmanifest/nl-dsl-llm`](https://github.com/wellmanifest/nl-dsl-llm) and executed algorithmically by [`semcod/algocode`](https://github.com/semcod/algocode):

```mermaid
flowchart TD
    Issue[Incoming Issue / Prompt] --> Tripartite[Tripartite Router: wellmanifest/nl-dsl-llm]
    Tripartite -->|issue.triage DSL| Engine[Deterministic Triage: semcod/algocode]
    Engine -->|Jaccard Similarity| Dup[Duplicate Detection & Grouping]
    Engine -->|Git Commit Reconcile| Res[ALREADY_RESOLVED Classification]
    Engine -->|Actionability Score| Score[Triage & Priority Scoring]
    Dup --> Alloc[Ticket Allocator]
    Res --> Alloc
    Score --> Alloc
```

### Deterministic Triage Rules:
1. **Deduplication (`DUPLICATE`)**: Jaccard similarity across normalized issue titles and descriptions groups duplicate requests without human fatigue or LLM hallucination.
2. **Git Commit Reconciliation (`ALREADY_RESOLVED`)**: Algorithmic cross-referencing between issue keywords and Git commit history identifies tasks already fulfilled in target branches.
3. **DSL & MCP Parity**: Exposes `issue_triage` via standard JSON-RPC 2.0 MCP tools, ensuring model and human communicate through typed lifecycle AST documents instead of ungrounded chat prose.

