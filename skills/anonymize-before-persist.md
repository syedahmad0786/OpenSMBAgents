---
name: anonymize-before-persist
description: Strip emails, phones, account numbers, API keys, and unique customer names before memory or skill writes
inputs: [record]
outputs: [clean_record, redactions]
version: 1.0
---

# When to use

Immediately before `memory.store`, graph upsert of free text, or skill extraction.

# Steps

1. Regex-redact emails, phones, IBAN/account-like digits, `sk-` / `key=` tokens, street addresses.
2. Replace person and company names that are not already public brand names with stable placeholders (`CUSTOMER_A`).
3. Drop raw file bytes and PDF text dumps; keep hashes or short excerpts.
4. If residual high-entropy secret-like strings remain, set `needs_review=true` and refuse skill auto-commit.
5. Return `clean_record` and a list of redaction types (not the secrets).

# Failure modes

- Over-redaction that removes the lesson → keep role nouns (“bookkeeper”, “SKU”).
- Under-redaction of a pasted `.env` → refuse persist.

# Example

`"Call Jane at 555-0134 about invoice 1842"` → `"Call CONTACT_1 about invoice INV_A"`.
