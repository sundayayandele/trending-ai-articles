# AI Agent FinOps and TokenOps — Part 3: Enterprise economics, Kubernetes and operating model

## Cloud, sovereign and hybrid deployment
| Architecture | Cost drivers | Best fit | Design concern |
|---|---|---|---|
| Managed model API | billable input/output/cache/tool meters, contractual terms | variable demand, fast adoption | rate changes and data residency |
| Self-hosted vLLM on Kubernetes | provisioned GPU-hours, power/hosting, storage, networking, ops labor | stable/high demand or sovereignty | utilization, capacity waste, SLO |
| Hybrid | both paths plus routing/control plane | varying risk and demand | no unauthorized cloud fallback |
| On-premises | depreciation, facilities, energy, platform staff | strict locality and predictable capacity | hardware lifecycle and utilization |

Managed API spend is largely variable within the contract. Self-hosted cost persists during idle hours. A GPU is not inherently economical merely because the model license costs zero.

## Self-hosted inference economics
Compute all-in inference pool per accounting period:
```text
C_pool = GPU rental/depreciation + CPU/RAM + storage + network
       + power/hosting (if not included) + platform labor + overhead
C_per_1M_output = C_pool / measured generated_tokens * 1,000,000
```
The output-only ratio is useful for comparisons solely if prompt distribution, output lengths, quality and latency are comparable. For allocation, use measured prefill/decode resource time or calibrated weighted usage; keep idle and unallocated buckets explicit. Avoid adding rental and power twice where bundled. Separate build-time training and evaluation costs from runtime but include them in fully loaded product cost as agreed with finance.

Illustrative: 2 GPUs at $2.50/GPU-hour x 730 hours = $3,650/month; other costs $1,100/month; pool $4,750/month. At measured output production of 250M tokens, pool cost is $19/M output; at 500M it is $9.50/M. This is hypothetical, not a hardware benchmark. Actual achievable throughput depends on model, quantization, prefill/decode, GPU memory, context, batch mix, TTFT and concurrency. Benchmark with [vLLM metrics](https://docs.vllm.ai/en/stable/design/metrics/) and actual hardware; monitor queued requests, throughput, prefix cache behavior, KV pressure and tail latency. Map metric names to your installed version.

## Break-even is workload-specific
For homogeneous accepted outcomes, compare managed variable direct cost per attempt m with self-hosted variable direct cost v and monthly fixed pool F. If m>v and comparable quality/SLO hold, break-even attempts = F/(m-v). Example F=$4,750, m=$0.044, v=$0.004 yields 118,750 attempts/month. This assumes sufficient capacity, equivalent non-LLM scope and no extra managed fixed costs. If a node count changes with volume, the curve is piecewise; if acceptance differs, compare cost per accepted outcome, not attempts. Model utilization at peak and idle; validate with load tests and contract rates.

## Reconciliation: operational truth vs payable truth
FOCUS 1.5 [AI Model Billing](https://focus.finops.org/docs/specification/v1-5/features/ai-model-billing) introduces normalized AI billing descriptions such as token direction and cache action in SKU price details. It is an exchange format for provider cost and usage, not a distributed agent trace specification. Use normalized bill data when supported, otherwise provider-specific adapters. Keep billed and effective cost distinct, preserve currency and period boundaries, and use an internal mapping for agent/run IDs. Confirm provider FOCUS version and availability rather than assuming broad adoption.

Daily pipeline: ingest provider usage and price catalogs -> validate schema and deduplicate -> aggregate ledger by vendor/account/SKU/day -> compare with billing export -> investigate late/unknown/mismatched meters -> append signed adjustments -> allocate shared platform pools -> publish product showback and financial controls. Month close: finance signs off reconciled balances, documents credits/tax/discount treatment and the allocation policy. Never sum event estimates and invoice charges as separate costs for the same usage.

Attribution fallback: direct ownership first; measured usage second; documented proportional allocation third; explicitly unallocated remainder. Never quietly assign unknown costs to a favored tenant.

## Operational SLOs and ownership
Illustrative starter gates, calibrate to risk and workload:
| Gate | Owner | Initial target |
|---|---|---|
| Metered dispatched attempts | platform | >=99.9%; track unknown separately |
| Unattributed spend | FinOps | <1% by reconciled cost |
| Daily cost divergence | FinOps + engineering | <=2% after known timing adjustments |
| Budget bypass | security | zero known bypass |
| Acceptance | product | no statistically/materially significant degradation beyond agreed tolerance |
| p95 run latency | SRE | workload-specific SLO |
| Unknown liabilities | platform | aged backlog reviewed daily |

Runbook: at high burn rate or runaway retries, freeze new runs or affected route, allow safe completion/cancellation according to policy, record liabilities, alert product/SRE/FinOps and preserve trace IDs. Restore using reviewed policy and test evidence. Treat price-card changes as controlled releases and audit rate lineage.

## Ninety-day implementation roadmap
- Days 1–30: inventory agents/owners/provider accounts; define outcome metrics and meters; connect billing data; instrument traces and event ledger; shadow reservations; produce baseline.
- Days 31–60: enforce budgets in low-risk pilot, implement retry/gateway/tool controls, test distributed atomicity and security, route canaries based on evals; build reconciliation and showback.
- Days 61–90: self-host benchmark, capacity/idle allocation, operational runbooks and reporting, product cost reviews, resilience testing; chargeback only when data quality is accepted.
- After 90 days: continuous cost/quality optimization, contract negotiations, seasonal forecasts, and controlled rollout to additional risk classes.

## Conclusion
The objective is not fewer tokens at any price. It is predictable, attributable and quality-qualified cost per outcome. TokenOps controls the execution path; FinOps accounts for the complete economic result. Together they make AI agents an engineering capability whose performance and spending can be governed.

## Sources
- [FOCUS specification and provider adoption](https://focus.finops.org/)
- [FOCUS 1.5 release scope](https://focus.finops.org/focus-1-5-release-scope/)
- [Total Cost of AI](https://www.finops.org/wg/total-cost-of-ai-tca/)
- [vLLM metrics](https://docs.vllm.ai/en/stable/design/metrics/)
- [FinOps for AI](https://www.finops.org/framework/technology-categories/ai/)
