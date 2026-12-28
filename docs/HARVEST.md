# Skill harvest ledger

The org's agent workspaces each grow their own `skills/` folder, and keep wired skills in
`.claude/skills/`. Once a week the **Skill Harvest** job judges both and copies the portable ones into `skills/domain/<domain>/` here, and this file is
its ledger: one row per workspace skill it has decided on.

> [!IMPORTANT]
> **A `mirrored` skill is a copy. Its source is the workspace repo.** Edit it there. The
> harvest re-syncs the mirror byte for byte when the source changes, and it flags a mirror
> that was edited here instead of overwriting it. The same goes for the roadmap routine:
> leave mirrored skills alone.

- **`mirrored`:** copied into `skills/domain/` at the source SHA shown.
- **`declined`:** judged at that SHA and not promoted, for the reason in the note. It's
  judged again if the source changes.
- A note starting `wired:` means the source is the workspace's `.claude/skills/<name>/`, not
  `skills/<name>/` (judged since 2026-11-27, audit R3).
`scripts/validate-skills.py` fails CI when a `skills/domain/` skill has no `mirrored` row here,
or has more than one. The four `fullstack-agent` skills (`debugging-methodology`,
`full-stack-feature`, `performance-optimization`, `testing-strategy`) left this ledger on
2026-11-22: their workspace was archived, so they moved to Core and are edited here.

The job runs Sundays at 08:00 as `\AI-Automation-Tools-Org\Integrate-Projects\Skill Harvest - Org Agents to agent-skills`.
It never pushes to `main`. Each run's changes arrive as one `harvest/auto-<date>` PR.

| skill | source repo | status | path | source SHA | date | note |
|:---|:---|:---|:---|:---|:---|:---|
| api-agent-research | api-agent | declined | n/a | `32524be` | 2026-11-29 | wired: names AGENTS.md and workspace scripts/; move the API-research rules into a portable skill in `skills/` |
| api-client-resilience | api-agent | mirrored | `skills/domain/api/api-client-resilience` | `88d9158` | 2026-10-25 | first harvest promotion, new Domain |
| api-integration-testing | api-agent | mirrored | `skills/domain/api/api-integration-testing` | `26ef9e2` | 2026-11-01 | first harvest promotion, new Domain |
| api-response-normalization | api-agent | mirrored | `skills/domain/api/api-response-normalization` | `3e60863` | 2026-10-04 | passes tier test — no workspace layout assumed |
| public-api-evaluation | api-agent | mirrored | `skills/domain/api/public-api-evaluation` | `67058e0` | 2026-11-08 | first harvest promotion, new Domain |
| rate-limit-and-quota-management | api-agent | mirrored | `skills/domain/api/rate-limit-and-quota-management` | `8cfcebc` | 2026-12-28 | passes tier test — no workspace layout assumed; re-synced 2026-12-28 from source upkeep commit, mirror unedited |
| build-estimation | business-agent | declined | n/a | `b671856` | 2026-11-29 | wired: names the workspace's /dev-day command; drop it and move to `skills/` |
| business-analysis | business-agent | declined | n/a | `183eef5` | 2026-11-29 | wired: names AGENTS.md; drop it and move to `skills/` |
| competitive-intel | business-agent | declined | n/a | `183eef5` | 2026-11-29 | wired: names AGENTS.md; drop it and move to `skills/` |
| customer-discovery | business-agent | mirrored | `skills/domain/business/customer-discovery` | `d0a3ca3` | 2026-09-27 | first harvest promotion, new Domain |
| decision-memos | business-agent | declined | n/a | `183eef5` | 2026-11-29 | wired: names AGENTS.md and decisions/; drop both and move to `skills/` |
| go-to-market | business-agent | mirrored | `skills/domain/business/go-to-market` | `99b6686` | 2026-11-01 | passes tier test — no workspace layout assumed |
| pricing-strategy | business-agent | mirrored | `skills/domain/business/pricing-strategy` | `2a71fbd` | 2026-11-08 | passes tier test — no workspace layout assumed |
| product-spec | business-agent | declined | n/a | `adbfdc7` | 2026-11-29 | wired: names AGENTS.md and decisions/; drop both and move to `skills/` |
| roi-modeling | business-agent | declined | n/a | `183eef5` | 2026-11-29 | wired: names AGENTS.md, decisions/ and a workspace command; drop them and move to `skills/` |
| shipping-discipline | business-agent | declined | n/a | `183eef5` | 2026-11-29 | wired: names AGENTS.md; drop it and move to `skills/` |
| technical-architecture | business-agent | declined | n/a | `183eef5` | 2026-11-29 | wired: names AGENTS.md and decisions/; drop both and move to `skills/` |
| asset-management | media-agent | declined | n/a | `9743780` | 2026-11-29 | wired: writes to workspace briefs/ (and names .claude/ or AGENTS.md); drop them and move to `skills/` |
| audio-production | media-agent | declined | n/a | `2dd6189` | 2026-12-13 | wired: writes to workspace briefs/ (and names .claude/ or AGENTS.md); drop them and move to `skills/`; re-judged 2026-12-13 after source change, still declined. |
| brand-creative | media-agent | declined | n/a | `9743780` | 2026-11-29 | wired: writes to workspace briefs/ (and names .claude/ or AGENTS.md); drop them and move to `skills/` |
| captions-and-accessibility | media-agent | mirrored | `skills/domain/media/captions-and-accessibility` | `7f2448d` | 2026-11-27 | first harvest promotion, new Domain; SHA moved from `5698b35` (media-agent's pre-rewrite history), content unchanged |
| image-generation | media-agent | declined | n/a | `2dd6189` | 2026-12-13 | wired: writes to workspace briefs/ (and names .claude/ or AGENTS.md); drop them and move to `skills/`; re-judged 2026-12-13 after source change, still declined. |
| media-rights-and-licensing | media-agent | mirrored | `skills/domain/media/media-rights-and-licensing` | `db9349e` | 2026-11-27 | passes tier test — no workspace layout assumed; re-synced by hand 2026-11-27 (source +4 lines on watermarks vs licences; mirror matched the old source, not hand-edited) |
| podcast-production | media-agent | declined | n/a | `9743780` | 2026-11-29 | wired: writes to workspace briefs/ (and names .claude/ or AGENTS.md); drop them and move to `skills/` |
| post-publish-analytics | media-agent | mirrored | `skills/domain/media/post-publish-analytics` | `2dd6189` | 2026-12-13 | passes tier test — no workspace layout assumed; SHA moved from `5698b35` (pre-rewrite history), content unchanged; re-synced 2026-12-13 from source upkeep commit, mirror unedited. |
| publishing-workflow | media-agent | declined | n/a | `9743780` | 2026-11-29 | wired: writes to workspace briefs/ (and names .claude/ or AGENTS.md); drop them and move to `skills/` |
| scriptwriting-storyboarding | media-agent | declined | n/a | `9743780` | 2026-11-29 | wired: writes to workspace briefs/ (and names .claude/ or AGENTS.md); drop them and move to `skills/` |
| social-media-content | media-agent | declined | n/a | `3351355` | 2026-11-29 | wired: writes to workspace briefs/ (and names .claude/ or AGENTS.md); drop them and move to `skills/` |
| video-production | media-agent | declined | n/a | `3351355` | 2026-11-29 | wired: writes to workspace briefs/ (and names .claude/ or AGENTS.md); drop them and move to `skills/` |
| youtube-production | media-agent | declined | n/a | `3351355` | 2026-11-29 | wired: writes to workspace briefs/ (and names .claude/ or AGENTS.md); drop them and move to `skills/` |
| comparative-religion | religion-agent | declined | n/a | `9a4d799` | 2026-11-29 | wired: requires the workspace fairness-reviewer agent; drop it and move to `skills/` |
| history-of-religions | religion-agent | declined | n/a | `9a4d799` | 2026-11-29 | wired: writes to the workspace sources.md; drop it and move to `skills/` |
| myth-and-motif-analysis | religion-agent | mirrored | `skills/domain/religion/myth-and-motif-analysis` | `9a4d799` | 2026-11-01 | passes tier test, new Domain |
| religious-calendars | religion-agent | mirrored | `skills/domain/religion/religious-calendars` | `9a4d799` | 2026-11-01 | passes tier test, new Domain |
| religious-demography | religion-agent | declined | n/a | `9a4d799` | 2026-11-29 | wired: writes to the workspace sources.md; drop it and move to `skills/` |
| religious-narratives | religion-agent | declined | n/a | `9a4d799` | 2026-11-29 | wired: relies on the workspace sacred-texts skill and its locus tags; drop it and move to `skills/` |
| sacred-texts | religion-agent | declined | n/a | `134d638` | 2026-11-29 | wired: runs workspace scripts/verify-quotes.py and writes sources.md; drop them and move to `skills/` |
| writing-about-religion | religion-agent | mirrored | `skills/domain/religion/writing-about-religion` | `9a4d799` | 2026-11-01 | passes tier test, new Domain |
| critical-appraisal | science-agent | mirrored | `skills/domain/science/critical-appraisal` | `de896fb` | 2026-11-01 | passes tier test, new Domain |
| experimental-design | science-agent | declined | n/a | `857adad` | 2026-11-29 | wired: writes projects/<slug>/plan.md and cites docs/reference/RESOURCES.md; drop them and move to `skills/` |
| literature-review | science-agent | declined | n/a | `9548d18` | 2026-11-29 | wired: runs workspace scripts/verify-citations.py on projects/<slug>/references.bib; drop it and move to `skills/` |
| reproducible-analysis | science-agent | declined | n/a | `ef47944` | 2026-11-29 | wired: hits a Windows absolute path (C:\); drop it and move to `skills/` |
| research-data-management | science-agent | mirrored | `skills/domain/science/research-data-management` | `c03aec5` | 2026-11-08 | passes tier test — no workspace layout assumed |
| scientific-databases | science-agent | declined | n/a | `3172bfc` | 2026-11-29 | wired: loads workspace scripts/envfile.py; drop it and move to `skills/` |
| scientific-figures | science-agent | mirrored | `skills/domain/science/scientific-figures` | `4b3c40d` | 2026-12-13 | passes tier test — no workspace layout assumed; re-synced 2026-12-13 from source upkeep commit, mirror unedited. |
| scientific-writing | science-agent | declined | n/a | `ef47944` | 2026-11-29 | wired: runs workspace scripts/verify-citations.py on projects/<slug>/; drop it and move to `skills/` |
| statistical-analysis | science-agent | declined | n/a | `ef47944` | 2026-11-29 | wired: reads projects/<slug>/plan.md and writes analysis/ in the project; drop them and move to `skills/` |
| ai-llm-security | security-agent | declined | n/a | `25ce3d7` | 2026-11-29 | wired: writes to workspace findings/, artifacts/ or recon/; drop them and move to `skills/` |
| cloud-and-container-security | security-agent | declined | n/a | `25ce3d7` | 2026-11-29 | wired: writes to workspace findings/, artifacts/ or recon/; drop them and move to `skills/` |
| code-security-review | security-agent | declined | n/a | `2bfa00d` | 2026-11-29 | wired: writes to workspace findings/, artifacts/ or recon/; drop them and move to `skills/` |
| cryptographic-analysis | security-agent | declined | n/a | `25ce3d7` | 2026-11-29 | wired: writes to workspace findings/, artifacts/ or recon/; drop them and move to `skills/` |
| detection-engineering | security-agent | declined | n/a | `2bfa00d` | 2026-11-29 | wired: says 'the other skills in this workspace'; reword and move to `skills/` |
| engagement-scoping | security-agent | declined | n/a | `2bfa00d` | 2026-11-29 | wired: says 'everything else in this workspace'; reword and move to `skills/` |
| exploit-development | security-agent | declined | n/a | `abb7f5b` | 2026-11-29 | wired: writes to workspace findings/, artifacts/ or recon/; drop them and move to `skills/` |
| grc-and-compliance | security-agent | mirrored | `skills/domain/security/grc-and-compliance` | `25ce3d7` | 2026-11-29 | wired: passes tier test; mentions sibling workspace skills only as pointers |
| iam-and-identity-security | security-agent | declined | n/a | `25ce3d7` | 2026-11-29 | wired: writes to workspace findings/, artifacts/ or recon/; drop them and move to `skills/` |
| incident-response-and-dfir | security-agent | declined | n/a | `25ce3d7` | 2026-11-29 | wired: writes to workspace findings/, artifacts/ or recon/; drop them and move to `skills/` |
| malware-analysis | security-agent | declined | n/a | `2bfa00d` | 2026-11-29 | wired: writes to workspace findings/, artifacts/ or recon/; drop them and move to `skills/` |
| mobile-app-pentest | security-agent | declined | n/a | `25ce3d7` | 2026-11-29 | wired: writes to workspace findings/, artifacts/ or recon/; drop them and move to `skills/` |
| network-and-infra-pentest | security-agent | declined | n/a | `25ce3d7` | 2026-11-29 | wired: writes to workspace findings/, artifacts/ or recon/; drop them and move to `skills/` |
| ot-ics-security | security-agent | declined | n/a | `25ce3d7` | 2026-11-29 | wired: writes to workspace findings/, artifacts/ or recon/; drop them and move to `skills/` |
| recon-and-osint | security-agent | declined | n/a | `2bfa00d` | 2026-11-29 | wired: writes to workspace findings/, artifacts/ or recon/; drop them and move to `skills/` |
| reverse-engineering | security-agent | declined | n/a | `2bfa00d` | 2026-11-29 | wired: writes to workspace findings/, artifacts/ or recon/; drop them and move to `skills/` |
| sailpoint-iiq-security-review | security-agent | declined | n/a | `25ce3d7` | 2026-11-29 | wired: writes to workspace findings/, artifacts/ or recon/; drop them and move to `skills/` |
| secure-architecture-and-remediation | security-agent | declined | n/a | `2bfa00d` | 2026-11-29 | wired: depends on the workspace's vulnerability-triage lifecycle (`remediated`); make it self-contained and move to `skills/` |
| security-metrics-and-posture | security-agent | mirrored | `skills/domain/security/security-metrics-and-posture` | `4e3948d` | 2026-12-13 | passes tier test — no workspace layout assumed; re-synced 2026-12-13 from source upkeep commit, mirror unedited. |
| security-report-writing | security-agent | mirrored | `skills/domain/security/security-report-writing` | `2bfa00d` | 2026-11-08 | passes tier test, new Domain |
| soc-operations | security-agent | declined | n/a | `25ce3d7` | 2026-11-29 | wired: writes to the workspace's detections/ folder; drop it and move to `skills/` |
| supply-chain-security | security-agent | declined | n/a | `25ce3d7` | 2026-11-29 | wired: writes to workspace findings/, artifacts/ or recon/; drop them and move to `skills/` |
| threat-intelligence | security-agent | mirrored | `skills/domain/security/threat-intelligence` | `25ce3d7` | 2026-11-29 | wired: passes tier test; mentions sibling workspace skills only as pointers |
| threat-modeling | security-agent | declined | n/a | `2bfa00d` | 2026-11-29 | wired: points at the workspace finding-verifier agent and vulnerability-triage; drop them and move to `skills/` |
| vulnerability-disclosure | security-agent | mirrored | `skills/domain/security/vulnerability-disclosure` | `25ce3d7` | 2026-12-28 | passes tier test — no workspace layout assumed; ledger SHA caught up 2026-12-28, mirror already matched source |
| vulnerability-triage | security-agent | declined | n/a | `2bfa00d` | 2026-11-29 | wired: writes to workspace findings/, artifacts/ or recon/; drop them and move to `skills/` |
| web-app-pentest | security-agent | declined | n/a | `2bfa00d` | 2026-11-29 | wired: writes to workspace findings/, artifacts/ or recon/; drop them and move to `skills/` |
