# Reference architecture

## 1. Logical architecture (synchronous controls and asynchronous accounting)
```mermaid
flowchart LR
  U[Business application] --> A[Agent orchestrator]
  A --> G[Identity-aware model gateway]
  A --> T[Authorized tool broker]
  G --> P[Policy and route selection]
  P --> B[Atomic budget ledger]
  T --> B
  P --> M[Managed model APIs]
  P --> V[Private vLLM inference]
  T --> X[Approved tools and retrieval]
  G -. usage .-> E[Durable metering pipeline]
  T -. usage .-> E
  A -. outcome .-> E
  E --> B
  E --> W[Usage warehouse]
  M -. invoice export .-> R[Reconciliation]
  V -. infrastructure charges .-> R
  W --> R
  R --> F[FinOps showback and product economics]
  F -. reviewed targets .-> P
```
Solid arrows denote logical service interactions; dotted arrows denote emitted data or reviewed policy feedback. No financial or tool authorization is delegated to the model. The ledger is authoritative for runtime reservations, not payable invoices.

## 2. Reservation and settlement sequence
```mermaid
sequenceDiagram
    participant A as Agent
    participant G as Gateway
    participant L as Budget ledger
    participant M as Model endpoint
    participant E as Durable usage outbox
    A->>G: Request + authenticated run identity
    G->>L: Reserve max expected cost atomically
    alt Budget or policy denied
        L-->>G: Deny
        G-->>A: Stop or approved replan
    else Admitted
        L-->>G: Reservation ID
        G->>L: Persist dispatch intent
        G->>M: Bounded inference
        alt Definitive response with usage
            M-->>G: Response and usage
            G->>E: Persist unique actual event
            E->>L: Idempotent settlement
            G-->>A: Result
        else Ambiguous dispatch or missing usage
            G->>L: Mark UNKNOWN; retain liability
            G-->>A: Uncertain result; no blind retry
        end
    end
```
A production transaction/outbox must commit the durable outcome before acknowledging financial event delivery. Retries have distinct attempt IDs; duplicate delivery of the same event does not charge twice.

## 3. Kubernetes/hybrid deployment
```mermaid
flowchart TB
  ID[Enterprise OIDC / workload identities] --> GW
  subgraph Trusted Kubernetes platform
    AG[Agent workloads] --> GW[Model gateway replicas]
    AG --> TB[Tool broker]
    GW --> PL[Policy service]
    PL --> PG[(PostgreSQL HA ledger)]
    TB --> PG
    GW --> INF[Private inference service]
    INF --> GPU[GPU node pool / vLLM]
    GW -.-> O[OTel collector]
    INF -.-> O
    TB -.-> O
    GW --> Q[Durable event outbox / queue]
    Q --> WH[(Cost warehouse)]
    O --> MON[Prometheus / Grafana / trace backend]
  end
  GW --> EG[Controlled egress]
  EG --> API[Approved cloud model APIs]
  TB --> DATA[Scoped enterprise data services]
  API -. billing .-> WH
  GPU -. allocated infrastructure cost .-> WH
  WH --> FIN[FinOps reconciliation and reporting]
```
Network policies and an externally enforced egress boundary prevent agents from bypassing the gateway; plain Kubernetes NetworkPolicy alone is insufficient if the CNI does not enforce it. GPU inference pools require node selectors, quotas, appropriately provisioned persistent storage and restricted workload identity. Use HA PostgreSQL with tested failover; no money decisions from stale read replicas. Separate trust boundaries by risk and tenant where required.

## 4. Financial data lineage
```mermaid
flowchart LR
  A[Run/attempt ID and owner] --> N[Normalize meter categories]
  P[Provider usage] --> N
  C[Versioned price card] --> N
  N --> L[Immutable event ledger]
  L --> S[Daily estimated cost]
  I[FOCUS or native provider bill] --> X[Reconcile by period and SKU]
  S --> X
  X --> D[Adjustment and exception records]
  D --> F[Reconciled product cost]
  H[Shared cost allocation] --> F
  O[Accepted outcome events] --> K[Cost per accepted outcome]
  F --> K
```
Trace data may be sampled; financial meter events may not. Retain currency and original quantities; aggregate with invoice-aligned dimensions. A ledger-to-billing mapping may be many-to-one.

## Deployment qualification
- Establish budget hierarchy and transaction isolation; handle deadlocks, duplicate IDs and stale reservations.
- Verify API usage contracts with captured redacted fixtures and price-version tests.
- Test workload identity, egress denial, region failover restrictions and vault-backed secrets.
- Implement queue replay, crash recovery, backup and restore, and invoice adjustment audit.
- Use canaries, load tests and quality evaluation before any production enforcement.

## Standalone vector illustrations
- [Logical control plane](control-plane.svg) ([Graphviz source](control-plane.dot))
- [Reservation state machine](reservation.svg) ([Graphviz source](reservation.dot))
- [Cost data lineage](reconciliation.svg) ([Graphviz source](reconciliation.dot))
