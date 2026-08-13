# Episodic memory schema

Vector-indexed records of **trajectories + verbal reflections** (Reflexion + Generative Agents memory stream).

```json
{
  "id": "ep_...",
  "workspace_id": "ws_local",
  "agent": "linkedin-thought-leadership-hooks-b2b-saas",
  "agent_version": "1.0",
  "task_id": "t_...",
  "task_type": "linkedin_posts",
  "timestamp": "2026-08-13T12:00:00Z",
  "outcome": "success | failure | partial",
  "eval_score": 4.5,
  "utility": 1.0,
  "trajectory": {
    "thoughts": [],
    "tool_calls": [],
    "observations": [],
    "artifact_summary": "3 posts for Series A launch"
  },
  "reflection": {
    "what_worked": "",
    "what_failed": "",
    "why": "",
    "lesson": "",
    "confidence": 0.0
  },
  "embedding_text": "agent + task + lesson (not raw PII)",
  "tags": ["linkedin", "b2b-saas"]
}
```

## Retrieve

`memory.retrieve({ "query": "<user task>", "k": 5, "filters": { "agent": "..." } })`

## Prune

Decay `utility` by 0.05 per unused week. Below 0.15, roll into a higher-level reflection and archive.
