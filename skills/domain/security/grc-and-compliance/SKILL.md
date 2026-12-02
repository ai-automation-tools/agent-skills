---
name: grc-and-compliance
description: >-
  Use for governance, risk, and compliance work — risk assessment and scoring, control
  mapping across NIST CSF 2.0 / ISO 27001:2022 / SOC 2 / CIS Controls v8, gap analysis,
  audit-evidence preparation, and policy generation — because the default failure is
  compliance theater: a wall of "controls" and a green dashboard that maps to no real
  risk and produces no evidence an auditor accepts, so the org is certified and still
  exposed. A control that isn't implemented, evidenced, and owned is a checkbox, not a
  control. Triggered by "risk assessment", "control mapping", "NIST CSF / ISO 27001 /
  SOC 2 / CIS", "gap analysis", "audit readiness", "compliance", "write a security
  policy", "vendor risk".
---

# GRC & compliance

The failure this skill exists to prevent is compliance theater — the register full of
controls marked "in place" that map to no real risk and would collapse the moment an
auditor asked for evidence. Compliance is a *byproduct* of managed risk, not the goal.
A framework mapped without asking "does this control actually reduce a risk we have,
is it really implemented, who owns it, and can we prove it" produces a certificate over
an exposed org — the most expensive kind of false assurance.

## Risk first, framework second

Start from a risk register, not a control checklist. Each risk: the asset and threat,
likelihood × impact scored on a stated scale, the owner, and the treatment decision
(mitigate / transfer / accept / avoid). **Accepted risk requires a named accountable
owner on record** — an unowned "accepted" risk is a risk nobody decided to accept.
Frameworks then tell you which controls address which risks; they don't replace the
risk analysis.

## Map controls once, satisfy many

Most orgs face several frameworks that overlap heavily. Map to a canonical control set
once, then cross-reference — a single access-control implementation typically satisfies
NIST CSF (PR.AA), ISO 27001:2022 (A.5.15–5.18), SOC 2 (CC6.x), and CIS Controls v8
(5, 6) at once. Maintain the crosswalk so evidence collected for one audit serves the
others, and a gap shows up against every framework it breaks, not just the one being
audited today.

## A control is real only when it's implemented, evidenced, and owned

Gap analysis is where theater dies. For each control, distinguish four states honestly:
not implemented, implemented but undocumented, documented but not operating, and
operating with evidence. Only the last is done. Auditors test **operating
effectiveness** over a period, not existence on a page — so the deliverable for each
control is the evidence artifact (the log, the config export, the ticket, the reviewed
access list) and its owner, not a status word. A control with no evidence and no owner
fails the audit regardless of the dashboard.

## Gaps, policies, and vendors

- **Gaps** are prioritized by the risk behind them, not by framework order — close the
  gap over a real exposure before the one that only dings a checklist.
- **Policies** must be enforceable and specific enough to audit against; a policy that
  states an aspiration with no measurable control behind it is another checkbox.
  Generate them tied to the controls they implement.
- **Third-party/vendor risk** inherits into your posture — a critical vendor's gap is
  your gap. Score vendors by the access and data they hold, not by questionnaire length.

Write the risk register, crosswalk, gap analysis, and evidence index to `docs/` (or
`reports/` for client-facing deliverables). Where GRC meets technical testing, the
findings from `code-security-review`, pentest skills, and `cloud-and-container-security`
are the *evidence* that a control does or doesn't operate — link them, don't restate
them.
