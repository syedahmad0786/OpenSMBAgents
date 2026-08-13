---
name: local-service-presence
goal: Secondary-city service business presence pack — GBP, review request, form-to-CRM map
agents:
  - local-seo-gbp-optimizer-secondary-cities
  - review-request-sms-email-local-services
  - form-to-crm-field-map-hubspot
  - sms-promo-compliance-local-retail
human_gates: [gbp.publish, sms.send, email.send, hubspot.property.create]
---

# Crew — Local service presence

## Edges

1. `local-seo-gbp-optimizer-secondary-cities` → `review-request-sms-email-local-services`  
   Artifact: confirmed city, service names, hours (no fake 24/7).
2. `review-request-sms-email-local-services` → `sms-promo-compliance-local-retail`  
   Artifact: SMS draft for CAN-SPAM/TCPA checklist (promo vs transactional).
3. `form-to-crm-field-map-hubspot`  
   Parallel: consult form fields reused, not duplicated.

## Shared memory

- Graph: `Business --located_in--> City`, `Business --uses_channel--> Google Business Profile`
- Never invent neighborhoods.

## Stop

False hours or review-gating language fails the crew.
