# AI Agent FinOps and TokenOps
**An enterprise engineering blueprint for architects, AI engineers and FinOps practitioners**  
Research baseline: 18 December 2026.

Agentic AI needs financial controls at the same granularity as execution. This independent reference architecture treats **TokenOps** as the operational discipline of measuring, budgeting and optimizing model consumption, not a formal standard. FinOps adds financial allocation, reconciliation, forecasting and business value.

## Publication series
1. [Why agents need a new cost-control architecture](articles/01-agent-finops.md)
2. [Engineering the TokenOps control plane](articles/02-tokenops-control-plane.md)
3. [Enterprise deployment, economics and operating model](articles/03-enterprise-finops.md)

## Architecture and decisions
- [Architecture blueprint and diagrams](architecture/blueprint.md)
- [Architecture decision records](adr/README.md)
- [Usage contract and reference rates](config/usage-contract.md)
- [Offline reference implementation](examples/tokenops.py) and [tests](tests/test_tokenops.py)

## Run the reference
Python 3.11+; no dependencies, credentials, network, GPU or paid model calls.
```sh
python -m unittest discover -s tests -v
python examples/tokenops.py
```
The sample implements a synchronized, in-memory reservation ledger with a versioned illustrative price card and idempotent settlement. It does not implement a production gateway, distributed persistence, provider adapters or an actual billing integration. All rates are synthetic; use your negotiated prices and verified provider usage in production.

## Review checklist
- Verify provider-specific token counting and billable meter definitions.
- Test tenant identity derivation, concurrency and failure cases using a persistent transactional store.
- Enforce data residency, policy allowlists, and independent approval of side-effecting tools.
- Calibrate quality and latency gates on business-specific evals before reducing cost.
- Reconcile provider charges and allocate idle GPU and shared platform costs.
- No production/SLA claims are implied by this repository.
