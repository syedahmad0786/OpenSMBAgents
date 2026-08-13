---
name: agency-retainer-qbr
goal: Retainer QBR pack from shipped work — scope, utilization, deck outline
agents:
  - retainer-scope-one-pager-marketing-shops
  - utilization-alert-explainer-10-person-agency
  - client-qbr-deck-outline-retainers
  - monthly-hours-true-up-email
human_gates: [email.send, hours.invoice, payroll.change]
---

# Crew — Agency retainer QBR

## Edges

1. `retainer-scope-one-pager-marketing-shops` → `client-qbr-deck-outline-retainers`  
   Artifact: in/out/hours so the deck cannot invent ROI.
2. `utilization-alert-explainer-10-person-agency` → `monthly-hours-true-up-email`  
   Artifact: over/under hours, no pay-cut language.
3. True-up draft + QBR outline stay files until a human sends.

## Stop

Unlimited hours, invented ROI, or mass-emailing every client fails the crew.
