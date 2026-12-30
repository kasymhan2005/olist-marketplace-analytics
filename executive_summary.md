# Executive summary | Olist Marketplace

## Problem

Olist attracted more active buyers and processed more merchandise volume in 2017, but only a small fraction of customers returned in the next month. The marketplace should investigate why first-time buyers do not return while reducing friction in the order journey.

## Evidence

- **Growth:** November 2017 peaked at R$1.004 million in monthly GMV and 7,313 active buyers. GMV per buyer ranged from R$127.14 to R$159.49 in Jan 2017–Aug 2018.
- **Retention:** median M1 cohort retention was 0.493%. The same 17 cohorts with six observable months had median M1 retention of 0.480% and M6 retention of 0.221%. Adjacent-month retention ranged from 0.236% to 0.826% in Feb 2017–Aug 2018.
- **Delivery:** 795 of 68,035 buyers with on-time first deliveries returned within 90 days after delivery (1.169%), versus 42 of 5,261 buyers with late deliveries (0.798%). The difference is 0.370 percentage points. This association may reflect customer, category, geographic or seasonal differences; it does not identify causal impact.

The evidence shows weak observed repeat behavior, but it does not alone establish whether Olist has product–market fit or whether it earns a profit.

## Prioritization

The sizing window is June 2017–August 2018. For repeat-order scenarios, use the median month-one cohort retention (0.493%) as a benchmark, not as an estimated causal uplift.

| Hypothesis | Projected additional orders | Impact | Confidence | Ease | ICE |
|---|---:|---:|---:|---:|---:|
| Fix order-processing cancellations | 480 | 4 | 8 | 6 | 192 |
| Introduce a payment option | 402 | 4 | 5 | 9 | 180 |
| Reduce delivery delays | 30 | 1 | 10 | 4 | 40 |

The cancellation scenario assumes all 480 historically canceled orders can be recovered and delivered. The payment scenario assumes 81,490 observed one-order buyers are eligible and the benchmark repeat rate is incremental. The delivery scenario applies the benchmark to 6,054 unique buyers with late deliveries. These are scenario estimates, not forecasts. For example, if only 50% of cancellations are recoverable, the impact score falls to 3, ICE to 144, and the payment hypothesis ranks higher. Investigate root causes before investing.

## Recommendation and experiment plan

First identify actionable order-processing failures; separate genuine customer-requested cancellations and other uncontrollable causes. Where it is ethical and operationally safe to test the change, randomize eligible buyers consistently into control (current experience) and treatment (improved processing). Fix any urgent defect for everyone rather than withholding a required fix.

| Type | Metric | Rationale |
|---|---|---|
| Target | Delivered orders per assigned eligible buyer within a prespecified window | Measures successful order completion without conditioning on a post-treatment event. |
| Proxy | Canceled orders per assigned eligible buyer | Checks whether processing failures decrease. |
| Guardrail | Late delivered orders per assigned eligible buyer | Detects a possible increase in delayed fulfillment. |
| Guardrail | Refund/complaint rate per assigned eligible buyer | Protects the customer experience; requires additional data. |

Define an exposure window and common follow-up period before randomization; analyze all assigned eligible buyers (intent-to-treat). Set the minimum detectable effect using historical buyer-level variance, 5% significance and 80% power; calculate sample size and duration before launch. Check assignment balance and instrumentation, avoid unplanned stopping, and report the target difference with a confidence interval. Evaluate effects against practical thresholds and guardrails before any rollout.

## Next steps

1. Audit cancellation reasons and quantify the genuinely addressable share.
2. Validate delivery and retention patterns across segments, accounting for purchase frequency.
3. Specify the failure fix, experiment eligibility and instrumentation; acquire cost and margin data to assess commercial impact.

No treatment effect or profit improvement is claimed from the historical data.
