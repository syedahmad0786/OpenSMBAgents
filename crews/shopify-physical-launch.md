---
name: shopify-physical-launch
goal: Ship a physical-goods SKU launch pack — PDP copy, cart recovery, shipping promise — without sending email or publishing the theme
agents:
  - pdp-copy-writer-shopify-physical
  - abandoned-cart-recovery-shopify-physical
  - cross-border-shipping-promise-writer
  - shopify-discount-stack-auditor
human_gates: [email.send, theme.publish, discount.create]
---

# Crew — Shopify physical launch

## Edges

1. `pdp-copy-writer-shopify-physical` → `abandoned-cart-recovery-shopify-physical`  
   Artifact: title, bullets, shipping/returns lines used in email 2.
2. `pdp-copy-writer-shopify-physical` → `cross-border-shipping-promise-writer`  
   Artifact: promised ship-by window (must match PDP).
3. `abandoned-cart-recovery-shopify-physical` → `shopify-discount-stack-auditor`  
   Artifact: any coupon mentioned in the sequence (flag stacking).

## Shared memory

- Graph: `SKU --sku_of--> Product`, `Product --has_policy--> shipping`, `Store --uses_tool--> Shopify`
- Episodic: last rejected discount and last cart-sequence lesson
- Workspace: one store per `workspace_id`

## Stop

If shipping promise on the PDP disagrees with the cart email, fail the crew and escalate. Do not send.
