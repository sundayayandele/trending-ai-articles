# Canonical metering contract (proposed v1)

| Field | Type / semantics |
|---|---|
| attempt_id | immutable globally unique ID per billable attempt; deduplication key |
| run_id, parent_run_id | business workflow correlation and hierarchy |
| tenant_id, product_id, agent_version | derived from registered authenticated identity |
| trace_id, span_id | optional diagnostic references |
| provider, account, model, SKU, region | billing dimensions |
| occurred_at | UTC time used for pricing and period mapping |
| rate_version, currency | effective price card and denomination |
| uncached_input, cache_read, cache_write, output | nonnegative mutually exclusive billable token counts for adapter-supported exclusive rates |
| reasoning_tokens | optional subset of output if provider reports it; not billed again |
| provider_usage | raw structured usage numbers, restrict access; no prompts |
| tool_units, tool_meter | separately billable tool quantities |
| cost_estimate, cost_actual | fixed-point amounts; unknown explicitly null |
| state | RESERVED, DISPATCHED, UNKNOWN, SETTLED, RELEASED |
| outcome_id | separately recorded and independently accepted; not inferred from response |

Illustrative reference rates (USD / 1M tokens): uncached input 2.00, cache read 0.20, cache write 2.50, output 8.00. Tool retrieval price $0.002/call. No provider association; no live pricing. Adapter must account for additive cache surcharges, tiers, negotiated rates and non-token meters. All normalized counts need explicit source semantics.

## Example metrics and operational queries (conceptual names)
- Daily cost = sum(settled estimated charges) grouped by currency, product, date; do not treat as invoice until reconciled.
- Budget remaining = limit minus booked liabilities minus outstanding reservations.
- Cache token hit ratio = cache-read tokens divided by total relevant input tokens, when compatible definitions exist.
- Outcome cost = fully allocated period cost divided by deduplicated accepted outcomes; report undefined when zero.
- Alert on burn-rate acceleration, aged UNKNOWN attempts, tenant-crossing identity, price-version mismatch, and resolution failures.
