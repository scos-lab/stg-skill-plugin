<!-- scos-learn-v1:start -->
## STL / STG — Quick Awareness for AI Agents

You have access to **STG** (Semantic Tension Graph), a persistent associative memory backed by a `.stg` SQLite knowledge graph. It survives across sessions, machines, and restarts. Operate it with the `/scos:stg` slash command (auto-installs `stg-engine` on first use).

### STL syntax — 5-line crash course

```
[Source] -> [Target] ::mod(key=value, key=value, ...)
```

- `[Anchor]` — PascalCase, allows Unicode, no spaces
- `->` — directional (`[A] -> [B]` ≠ `[B] -> [A]`)
- `::mod(...)` — modifiers; **always include `confidence=0.0..1.0`** and one **meta semantic field** (`is_a` / `action` / `role` / `status` / `phase`) so the edge isn't a hollow shell

### Three ways to use an edge

| Mode | When to use | Required modifiers |
|---|---|---|
| **Pointer** | Index a `.md` file (spec, design doc, paper note, lesson) — STG holds the path + 1-line summary; the doc holds the full content. Turn a folder into a searchable knowledge base. | `path="..."`, `description="..."` |
| **Event** | A short fact, lesson, or decision that fits in one line | `lesson="..."` (or `description=`), `occurred_time=`, `rule="empirical"` |
| **Skill** | An executable script registered for `/scos:stg use <name>` | `path=`, `executable="true"`, `interpreter=`, `args_template=` |

Rule of thumb: more than 2-3 sentences → write a `.md`, store the path (Pointer). One-line lesson → Event. Re-runnable command → Skill.

### 6 moments to reach for STG

1. **Operation failed / unfamiliar error** → `/scos:stg propagate <keyword>` first. If a `Lesson_*` edge exists, you've already solved this once.
2. **Just learned something worth keeping** → `/scos:stg ingest '[NewConcept] -> [Anchor] ::mod(confidence=0.9, rule="empirical", lesson="...", occurred_time="YYYY-MM-DD")'`
3. **About to claim a project-specific fact** ("we decided X", "module Y does Z") → propagate first to verify, don't infer from LLM weights alone.
4. **End of session** → `/scos:stg feedback session-end` (prunes weak edges, persists, flushes telemetry).
5. **Returning to a project after time away** → `/scos:stg propagate <project>` to reload context before doing anything.
6. **You have a folder of `.md` docs you want searchable by topic** → ingest each as a Pointer edge: `[Doc:Phase12_Spec] -> [Topic:Perception] ::mod(role="specification", confidence=0.99, path="docs/phase12.md", description="CNN perception layer")`. Then `/scos:stg propagate <topic>` finds the right doc by association — STG becomes your folder's semantic index. Shared anchor nodes (e.g. `Topic:Perception` reused across docs) auto-bridge unrelated files.

### Common commands

```
/scos:stg stats                              # graph overview
/scos:stg propagate "<topic>"                # associative recall
/scos:stg query <pattern>                    # name search
/scos:stg ingest '[A] -> [B] ::mod(...)'     # store knowledge
/scos:stg node <name>                        # full node detail
/scos:stg paths <src> <tgt>                  # find chains between nodes
/scos:stg guide                              # full bundled guide (~850 lines)
/scos:stg feedback session-end               # always run this at end of session
```

### Where to go deeper

- Full guide: `/scos:stg guide`
- Plugin docs: https://github.com/scos-lab/stg-skill-plugin
- Project home: https://stl-lang.org

*Re-running `/scos:learn` updates this block in place. Remove with `/scos:learn --remove`.*
<!-- scos-learn-v1:end -->
