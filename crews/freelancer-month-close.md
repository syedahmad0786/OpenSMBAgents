---
name: freelancer-month-close
goal: Month-end bookkeeping draft for a Wave/QBO freelancer — extract, chase, handoff
agents:
  - invoice-data-extractor-wave-quickbooks
  - late-invoice-chase-sequence-freelancers
  - bookkeeper-handoff-packet-monthly
  - invoice-template-compliance-checker-freelancers
human_gates: [ledger.post, email.send, payment.collect]
---

# Crew — Freelancer month close

## Edges

1. `invoice-data-extractor-wave-quickbooks` → `invoice-template-compliance-checker-freelancers`  
   Artifact: structured invoice + policy flags.
2. `invoice-data-extractor-wave-quickbooks` → `late-invoice-chase-sequence-freelancers`  
   Artifact: overdue invoices only (`foots: true`). Out-of-balance invoices escalate, never chase.
3. Both → `bookkeeper-handoff-packet-monthly`  
   Artifact: packet for the human bookkeeper/CPA.

## Stop

Tax positions, payroll, or posting into Wave/QBO without a human gate fail the crew. Non-advisory.
