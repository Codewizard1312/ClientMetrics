# ClientMetrics — Business Recommendations & Prioritized Retention Roadmap

Every recommendation below is directly traceable to a verified analytical finding in the Databel snapshot (n = 6,687). Estimated financial benefits from retention campaigns are **simulated what-if outputs** under documented assumptions (`70%` gross margin, `$350` CAC, `$25` contact cost, `20%` non-churner discount leakage) and require randomized holdout A/B validation before scaling.

## Prioritized Initiatives

| ID | Initiative | Department | Horizon | Priority | Impact / Effort | Verified Finding | Recommended Action |
|---|---|---|---|---|---|---|---|
| REC-01 | Service Escalation Recovery Desk | Customer Care | 0–3 mo | High | 9 / 4 | 3+ support calls churn at **87.5%–100.0%** | Route 2nd-call customers directly to Tier-2 resolution with fee-waiver authority & 48-hr callback |
| REC-02 | Month-to-Month to Annual Migration | Retention & Pricing | 0–3 mo | High | 10 / 5 | MTM churns at **46.3%** (1,579/3,411) vs **11.3%** (1-Yr) & **2.8%** (2-Yr) | Offer 10–15% 12-mo loyalty discount + protection trial for high-value MTM upgrades |
| REC-03 | Competitive Win-Back & Device Refresh | Product & Marketing | 3–6 mo | High | 8 / 7 | Competitor exits drive **44.8%** (805) of churn | Price-match tier + trade-in device refresh for tenured high-ARPU customers |
| REC-04 | Intl Plan Bill-Shock Intervention | Revenue Ops / Product | 0–3 mo | Medium | 7 / 3 | **2,097** active intl callers have no Intl Plan | Trigger automated right-sizing SMS/email moving pay-as-you-go callers to flat-rate Intl Plan |
| REC-05 | Unlimited Data Plan Value Audit | Network & Product | 3–9 mo | Medium | 7 / 6 | Unlimited Data churns at **32.1%** vs **16.1%** capped | Audit throttling, speed SLAs & pricing transparency for Unlimited tier |
| REC-06 | Regional Churn Taskforce | Regional Operations | 3–6 mo | Medium | 6 / 5 | High-churn hotspots (e.g., CA stands out red on US map) | Benchmark local coverage, dealer onboarding & competitor promos in top-10 churn states |
| REC-07 | Support QA & Self-Service Overhaul | CX & Digital | 6–12 mo | High | 8 / 8 | Attitude category drives **287** churn exits (~16%) | Call QA coaching, sentiment alerts & modernized self-service billing portal |
| REC-08 | CRM Churn-Propensity Integration | BI & Data Science | 1–3 mo | High | 9 / 4 | ML flags **165** active High/Critical accounts (**$17,023/mo** active RAR overall) | Push weekly OOF churn scores + top-3 TreeSHAP drivers into CRM with A/B holdouts |

## Phased Implementation Roadmap

1. **Phase 1 (Days 1–90 — Quick Wins & Risk Containment):** Launch `REC-01` (2nd-call escalation routing), `REC-02` (Balanced scenario targeting 132 High/Critical active accounts: est. **69.6% ROI**, `$4,193` net benefit over 12 mo), `REC-04` (intl bill-shock upsell), and `REC-08` (weekly ML scoring feed with holdout control group).
2. **Phase 2 (Months 3–6 — Structural Defense):** Roll out `REC-03` (competitive device/speed refresh) and `REC-06` (state-level churn taskforce focused on top-10 churn states).
3. **Phase 3 (Months 6–12 — Experience Modernization):** Execute `REC-05` (Unlimited plan value audit) and `REC-07` (QA coaching + self-service billing portal).