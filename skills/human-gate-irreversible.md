---
name: human-gate-irreversible
description: Block send, pay, file, delete, or mass-message actions until an explicit human approval token is present
inputs: [action_type, payload_summary, approval_token]
outputs: [allowed, reason]
version: 1.0
---

# When to use

Before email send, SMS send, ACH/card charge, invoice void, legal filing, employee termination comms, production deploy, or bulk CRM overwrite.

# Steps

1. Classify `action_type` against the irreversible list.
2. If not irreversible, return `allowed=true`.
3. If irreversible and `approval_token` matches the harness nonce for this `task_id`, return `allowed=true`.
4. Else return `allowed=false` and a one-screen summary for the human (what, who, count, undo?).
5. Never retry-around the gate via Reflexion.

# Failure modes

- Agent “approves itself” in the reflection → still deny.
- Partial send APIs (BCC still sends) → treat as send.

# Example

Abandoned-cart sequence **draft** is allowed. `email.send` of that sequence is denied until the founder clicks approve.
