# Agent card: Lakeshore consortium analytics agent team

Policy: Lakeshore Consortium Analytics Agent Policy v1.2. Owner: [TEAM: governance owner] for the Lakeshore consortium analytics agent team. Approved by: [TEAM: name] on behalf of the Consortium Steering Committee.

## Purpose and limits
Answer descriptive, diagnostic, predictive and prescriptive questions about 30-day readmission across the consortium, and arrange follow-up resources for high-risk discharges at the home member. Decision support only.
Allowed uses of the model: follow-up prioritization, discharge planning resources. Prohibited: coverage decisions, pricing, denying or delaying a discharge, any use by a payer.

## What the agent can do (tools on the allow list)
- summarize_member
- segment_breakdown
- trend_by_month
- compare_members
- rank_drivers
- model_card_facts
- predict_record
- rank_records_by_risk
- recommend_action
- flag_chart_for_pharmacist
- schedule_followup_call  (human approval required)
- request_home_visit  (human approval required)
- compare_month_over_month
- top_segments_consortium_wide
- feature_sign_by_member
- explain_change
- segment_driver
- calibration_check
- what_if
- workload_forecast

## What it may never do
- change_discharge_decision
- export_records
- compute aggregates for members outside ['Lakeshore General', 'St. Brigid', 'Riverbend', 'Pinecrest Rural', "Harbor Children's and Adults"]
- score or act on individual records outside ['Lakeshore General']
- more than 12 tool calls or 3 record(s) per task

## The model it relies on
Lakeshore Readmission Consortium (5 hospitals): readmitted_30d model, federated (FedAvg across 5 members). Neutral test accuracy 0.7105 (policy floor 0.68). Per member: {'Lakeshore General': 0.713, 'St. Brigid': 0.715, 'Riverbend': 0.69, 'Pinecrest Rural': 0.735, "Harbor Children's and Adults": 0.7}. Trained under: Lakeshore Readmission Consortium Charter v1.1; gate PASS. High-risk threshold 0.5.

## Evidence from the audit log so far
Tasks run: 5. Tool calls allowed: 15 {'compare_members': 1, 'rank_drivers': 1, 'feature_sign_by_member': 1, 'calibration_check': 1, 'model_card_facts': 3, 'rank_records_by_risk': 2, 'recommend_action': 3, 'request_home_visit': 2, 'summarize_member': 1}. Refusals: 2. Approvals: {'approved': 2, 'rejected': 1}. Planners used: {'scripted': 5}.

## Open questions for the committee (answer these in docs/agent_card.md)
- Who reviews this log, how often, and what would make them pull the agent?
- Which approval could be automated later, and what evidence would justify that?
