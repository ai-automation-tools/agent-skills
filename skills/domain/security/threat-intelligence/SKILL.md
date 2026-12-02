---
name: threat-intelligence
description: >-
  Use when producing or consuming cyber threat intelligence — the intelligence cycle,
  IOC extraction/normalization/enrichment, STIX/TAXII and MISP, structured analytic
  models (Diamond, Kill Chain, ATT&CK), source and confidence scoring, actor/campaign
  tracking, and finished reporting — because the default failure is a pile of indicators
  with no assessment: a list of IPs and hashes tells a defender nothing about who, why,
  or what to do, and unscored attribution stated as fact is how CTI misleads instead of
  informs. Triggered by "threat intel", "CTI", "IOCs", "STIX/TAXII", "MISP", "who is
  this actor", "attribution", "enrich these indicators", "intel report", "Diamond
  Model".
---

# Threat intelligence & CTI

Intelligence is an *assessment*, not a data dump. The failure this skill exists to
prevent is the deliverable that lists two hundred indicators and concludes nothing —
the reader gets IOCs with no confidence, no relevance to their environment, and no
recommended action, which is data, not intelligence. The second failure is attribution
stated as fact: "this is APT-X" written without a confidence level and the evidence
behind it turns a hypothesis into a claim the reader will act on and you can't stand
behind.

## Work the intelligence cycle, starting from a requirement

Don't collect first. Start from the question the intelligence must answer (the priority
intelligence requirement) — "are we exposed to the actor hitting our sector," not
"gather everything." Then collect, process, analyze, and disseminate against *that*.
Intel with no requirement behind it is trivia; intel tied to a decision the consumer
faces is useful.

## Handle indicators as evidence, with hygiene

- **Extract & normalize** — pull IOCs (IPs, domains, hashes, URLs, TTPs) into a
  consistent schema; defang for reporting (`hxxp://`, `1.1.1[.]1`) so a report can't
  become an accidental click-through.
- **Enrich** — passive DNS, WHOIS, reputation, sandbox linkage — but note that active
  enrichment (resolving/probing an adversary's live infrastructure) can tip them off;
  prefer passive sources and, if a lookup touches attacker infra, treat it like any
  active technique and check scope.
- **Score every source and indicator** — admiralty-style source reliability +
  information credibility, and a confidence level on each assessment. An IOC with no
  provenance and no confidence is a liability, not an asset.
- **Age and expire** — indicators rot. A C2 IP is worthless (or actively harmful, as a
  false positive) months later. Feed hygiene is part of the job.

## Structure the analysis so it survives scrutiny

Use the models as reasoning tools, not decoration: the **Diamond Model** (adversary,
capability, infrastructure, victim) to organize what's known, the **Cyber Kill Chain**
for where in the intrusion the activity sits, and **MITRE ATT&CK** for TTPs — mapped to
technique IDs so a defender can pivot straight to detection (`detection-engineering`)
and the incident side (`incident-response-and-dfir`). Keep assumptions and intelligence
gaps explicit; naming what you *don't* know is what separates analysis from assertion.

**Attribution discipline:** attribution is a graded assessment, never a headline. State
it with a confidence level and the evidence, distinguish a named actor from a cluster
of activity, and account for false flags and shared tooling. "Assessed with moderate
confidence" is honest; "it was APT-X" usually isn't.

## Produce finished intelligence, and make it interoperable

Lead every product with a BLUF (bottom line up front) — the assessment and the
recommended action, before the supporting detail — so a decision-maker gets the point in
the first paragraph. Apply a TLP marking. Export machine-readable indicators in
STIX 2.1 for TAXII/MISP sharing so the intel feeds tooling, not just a PDF. Write
products to `reports/` (or `docs/` for internal working notes); the IOCs and ATT&CK
mappings feed detection and IR directly.
