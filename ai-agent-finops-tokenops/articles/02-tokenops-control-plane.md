# AI Agent FinOps and TokenOps — Part 2: Engineering a policy-driven control plane

## Reference pattern
Place a model gateway between orchestrators and inference endpoints. The gateway authenticates workload identity, binds registered tenant and cost center, selects eligible routes under policy and asks a budget service for an atomic reservation. An agent SDK instruments runs and tool calls; a tool broker enforces independent authorization and tool spend limits. Direct provider access is blocked by controlled egress. A gateway alone cannot see end-to-end outcomes, so the orchestrator must propagate a trusted run ID.

See [architecture diagrams](../architecture/blueprint.md). The design separates synchronous enforcement from asynchronous observability, usage settlement and financial reconciliation.

## Request lifecycle
1. Register agent version, owner, allowed models/tools, risk class, data regions, budgets and evaluation profile. Identity comes from signed workload claims, not prompt content.
2. Estimate input with the target tokenizer; bound output including any reasoning allowance that is billed as output. Include tool and retry reserve separately. Use conservative rates if cache eligibility is uncertain.
3. Enforce tenant, product, run and concurrency ceilings in one transactional reservation, not sequential checks. Include known costs and outstanding reservations. Apply per-provider requests/tokens-per-minute independently.
4. Send with model ID, max output, deadlines and trace correlation. Treat each provider attempt including retries as a different event. Never replay a non-idempotent tool blindly.
5. On completion, read the actual provider usage, store an immutable metering event, and settle the reservation once. If stream usage is unavailable or the network times out after dispatch, record UNKNOWN, retain the liability and reconcile. Release only conclusively unspent reservations.
6. Attribute to the run and evaluate outcome independent of status code. Publish metrics using bounded labels; store per-run details in a governed event ledger.
7. Monitor drift between estimated and realized cost. Reconcile invoices and apply compensating events, never rewrite history.

## Atomicity and unknown spend
A pre-request check of balance without reservation permits two concurrent children to spend the same budget. Use a durable PostgreSQL transaction locking hierarchical budget rows in deterministic order; unique keys enforce idempotency. Reserve, dispatch-intent/outbox and state transition must be explicit. The asynchronous dispatcher has at-least-once delivery; a provider may not implement idempotency, so ambiguous dispatch cannot be retried automatically.

When actual cost exceeds the estimate, record the true charge; freeze further admissions if the available balance is exhausted. A local hard cap cannot guarantee an external invoice cap when a provider bill arrives late, a price changes, a request is non-cancellable or usage is unknown. Use provider caps, bounded output, reservations and anomaly shutdown as layered defenses.

## Routing: optimize under constraints
Filter candidate routes by residency, permitted provider, model capabilities, context limit, security and evaluation score before cost ranking. Among eligible models choose the expected cost of an accepted outcome subject to latency and queue constraints. Include escalation probability and retries. Do not select the cheapest per-token model blindly: tokenizer changes, longer outputs and quality failures can reverse the result. A fallback route must pass the same constraints and obtain additional reservation.

| Control | Design | Trade-off |
|---|---|---|
| Context trimming | Relevance-ranked chunks, validated summaries, hard context bounds | May remove evidence |
| Prefix caching | Stable policy/system prefix, tenant-scoped cache keys | Cache hit is workload-dependent; eviction costs |
| Semantic caching | Only low-risk repeatable tasks, identity/ACL and version-aware keys | Stale or cross-tenant leakage |
| Model cascade | Smaller eligible model first, deterministic escalation | Double inference on escalation |
| Structured outputs | Constrained schema, bounded fields, deterministic validation | Some models cannot satisfy schemas |
| Batch execution | Async jobs within explicit completion SLO | Delayed results |
| Loop termination | Step/token/cost/deadline limits and cycle detection | Some legitimate complex jobs need escalation |

For context compaction preserve policy text, evidence citations and tool state; never truncate a security instruction to meet a budget. In streaming, client disconnect is not proof provider cancellation. Meter what was billed, not just displayed text.

## Telemetry and data architecture
OpenTelemetry [GenAI attribute registry](https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/) provides common operation/model and usage fields, with cache fields included in input counts when present. Versions and stability of conventions must be checked when adopting an SDK. Use traces for diagnosis, metrics for aggregate SLOs, and an unsampled durable event stream for financial metering. Avoid full prompt capture by default; redact secrets and personal data at source.

| Signal | Proposed internal measure | Warning |
|---|---|---|
| Model tokens | counters by model/region/direction | cache subsets not additional totals |
| Spend | booked estimated cost, currency | not invoice truth |
| Reservation pressure | outstanding / budget | never sum different currencies |
| Cost per outcome | daily cost/accepted outcome | include failed runs; zero denominator = undefined |
| Quality | independently accepted/attempted | exclude duplicate outcomes |
| Latency | p50/p95/p99 run duration and TTFT | do not average percentiles |
| Anomaly | burn rate, retry ratio, unknown liabilities | alerts require minimum sample volume |

Use a separate ledger table rather than telemetry sampling for monetary values. Usage events are immutable; periodic aggregate rollups support dashboards and showback. Event IDs, tenant IDs, trace IDs can be high cardinality and should not become unrestricted metric labels. Version rate cards and keep original provider usage alongside normalized meter categories. A source outage must be observable; unknown costs are not zero.

## Threat model and safeguards
- Budget bypass: restrict egress, use workload auth, rotate scoped provider keys, deny unsigned tenant claims.
- Prompt injection through tools: isolate instructions from data; enforce allowlists, parameter validation and approval gates outside the model.
- Cross-tenant leakage: isolate caches, credentials and ledger access; verify tenant scope server-side.
- Replay/double settlement: unique attempt ID, atomic state transitions and reconciliation.
- Denial of wallet: rate limits, concurrency windows, quota exhaustion alerts, per-run liability, kill switches.
- Telemetry manipulation: append-only events, restricted write roles and independent provider statements.
- Control-plane outage: fail closed for new paid requests by default; explicitly approved bounded offline quotas only if required for critical availability.

## Tests before rollout
Replay fixed evaluation datasets and adversarial prompts. Test duplicate events, parallel reservations, stale rates, partial streaming usage, unknown dispatch, retry storms, tenant spoofing and loss of ledger connectivity. Evaluate routing A/B against acceptance and p95 latency; use shadow estimates first and promote only after review. The [reference implementation](../examples/tokenops.py) demonstrates core arithmetic and state transitions offline; it is not distributed.

## Sources
- [OpenTelemetry GenAI attributes](https://opentelemetry.io/docs/specs/semconv/registry/attributes/gen-ai/)
- [OpenTelemetry GenAI observability](https://opentelemetry.io/blog/2026/genai-observability/)
- [OpenAI pricing and metering categories](https://platform.openai.com/pricing/)
- [Anthropic API documentation](https://docs.anthropic.com/en/api/claude-on-amazon-bedrock)
- [vLLM metrics](https://docs.vllm.ai/en/stable/design/metrics/)
