Use STL node network format for compaction. Follow STL Ingest Methodology v1.0.

## Rules

1. Extract all meaningful nodes (decisions, discoveries, tasks, questions, conclusions)
2. Deduplicate — merge semantically identical nodes, keep the most information-rich version
3. Filter — discard: intermediate trial-and-error, repeated tool calls, resolved issues with no downstream impact
4. **Every edge MUST carry at least one meta semantic field** (the edge's soul — without it, the edge is an empty shell):
   - `is_a`     → "A is a kind of B"              (taxonomy / classification)
   - `action`   → "A does something to/toward B"  (behavior / causation)
   - `role`     → "A serves as R in B"            (functional purpose)
   - `status`   → "A is in state S re: B"         (lifecycle / deprecation)
   - `phase`    → "A occurs during phase P"       (temporal)
   - `relation` → last-resort general field (avoid if any above fits)
   Choose the MOST SPECIFIC field. Retired: ~~`type`~~/~~`kind`~~ → `is_a`; ~~`predicate`~~ → `action`/`role`.
5. **`confidence` is REQUIRED on every edge** (propagation weight; defaults to 0.5 if omitted). Calibrate:
   0.95-1.0 definitional | 0.85-0.94 strong evidence | 0.70-0.84 moderate | 0.50-0.69 uncertain | <0.50 don't ingest
6. Pending tasks MUST have `status="pending"`, completed tasks `status="done"`
7. Mark edges worth persisting to STG with `stg_candidate=true`:
   - YES: lessons/pitfalls, architectural decisions, discoveries, feedback/preferences
   - NO: code changes already in git, transient status, edges already ingested this session

## Format (every example carries meta semantic field + confidence)

```
[Decision_X] → [Outcome_Y] ::mod(action="dictates", confidence=0.9, reason="...", context="...")
[Task_A] → [Target_State] ::mod(status="pending", confidence=0.9, blocker="...", next_step="...")
[Task_B] → [Result] ::mod(status="done", confidence=0.95, summary="...")
[Discovery] → [Implication] ::mod(is_a="empirical_finding", confidence=0.85, description="...", source="file:path")
[Error] → [Solution] ::mod(action="resolved_by", confidence=0.9, rule="empirical", lesson="...", affected="...")
[Lesson_X] → [Domain_Y] ::mod(is_a="architectural_lesson", stg_candidate=true, confidence=0.9, lesson="...")
[Skill_X] → [Target] ::mod(role="playbook", stg_candidate=true, confidence=0.9, path="...", description="...")
[User_Feedback] → [Future_Behavior] ::mod(action="constrains", stg_candidate=true, confidence=0.95, lesson="...")
```

## Anti-patterns (don't do this)

```
❌ [A] → [B] ::mod(confidence=0.9, path="file.c")       # no meta field — empty shell
❌ [A] → [B] ::mod(action="related", confidence=0.9)    # generic meta value — says nothing
❌ [A] → [B] ::mod(is_a="thing")                        # no confidence — defaults to 0.5
```
