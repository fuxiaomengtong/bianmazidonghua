# Coding Layers Compatibility And Target Schema

This document is a methodology/schema draft. It does not rename current CLI commands, file names, indexes, or runtime schemas.

## Current Compatibility Layer

The current engineering workflow still uses:

```text
transcript_human -> open -> axial -> selective -> learning update
```

The methodology direction is:

```text
transcript_human -> open coding -> focused coding -> theoretical coding -> learning update
```

Compatibility mapping:

| Current engineering layer | Methodology position | Current interpretation |
| --- | --- | --- |
| `open` | open coding | Close-to-material coding of actions, judgments, tensions, in-vivo language, and experience units. |
| `axial` | focused coding + axial analysis compatibility layer | Focused/category candidates plus axial-style dimensions, related open evidence, mechanism memos, and boundaries. |
| `selective` | theoretical coding + selective analysis compatibility layer | Theoretical/storyline candidates plus core category candidates, category relations, candidate propositions, tensions, and recheck notes. |

Do not bulk-rename `axial` to `focused` or `selective` to `theoretical` until the compatibility mapping, schema fields, tests, and migration path are stable.

## Method Rules

- Open coding answers: what is happening in this material?
- Focused coding answers: which open codes are most useful, frequent, explanatory, or category-like?
- Theoretical coding answers: how do focused codes relate, branch, explain process, and support candidate propositions?
- Axial analysis is a relation-analysis tool inside focused/theoretical work, not necessarily a separate final stage.
- Selective analysis is a core-category/storyline-selection step inside theoretical coding, not final theory by itself.
- Mechanism statements should not be category/code names.
- Storylines and propositions remain candidates until human-confirmed and tested against negative cases.

## Current Runtime Fields

Current `open` rows already support:

```json
{
  "segment_id": "...",
  "speaker_role": "被访谈者",
  "raw_text": "...",
  "context_window": "...",
  "open_code_id": "...",
  "open_code_label": "...",
  "open_code_notes": "...",
  "evidence_span": "...",
  "coder_version": "..."
}
```

Current `axial` rows should be interpreted as focused/category candidates plus axial analysis:

```json
{
  "axial_code_id": "...",
  "axial_label": "category or focused-code candidate, not a full proposition",
  "definition": "...",
  "related_open_code_ids": "...",
  "related_open_code_labels": "...",
  "mechanism_summary": "mechanism memo / relation explanation",
  "boundary_notes": "scope, exclusions, internal variation",
  "coder_version": "..."
}
```

Current `selective` rows should be interpreted as theoretical/storyline candidates:

```json
{
  "selective_code_id": "...",
  "core_category": "candidate core category",
  "storyline_label": "candidate storyline, not final theory",
  "related_axial_code_ids": "...",
  "related_axial_labels": "...",
  "supporting_open_code_ids": "...",
  "supporting_open_code_labels": "...",
  "storyline_summary": "...",
  "process_model_notes": "...",
  "integration_rationale": "...",
  "boundary_or_tension_notes": "...",
  "coder_version": "..."
}
```

## Future Focused Coding Target Schema

Future dedicated focused coding rows can be introduced gradually without breaking current `axial` artifacts.

```json
{
  "focused_code_id": "fc_001",
  "focused_code_name": "平台特性",
  "source_open_code_ids": ["op_003", "op_011"],
  "source_open_code_labels": ["..."],
  "why_focused": "Why this candidate is analytically useful across open codes.",
  "dimensions": ["匿名性", "可见性", "传播扩散", "举报机制"],
  "supporting_evidence_count": 0,
  "status": "candidate",
  "boundary_notes": "What this category does and does not cover.",
  "axial_analysis": {
    "conditions": [],
    "actions_interactions": [],
    "consequences": [],
    "boundary_conditions": []
  },
  "mechanism_memo": "Relation explanation; not the focused_code_name.",
  "coder_version": "auto_or_human"
}
```

Focused code names may be concise, such as `平台特性`, `群体排斥`, or `旁观者风险感知`, but the row must carry evidence, dimensions, boundaries, and relation memos so the name does not collapse into a vague topic bucket.

## Future Theoretical Coding Target Schema

Future dedicated theoretical coding rows can be introduced gradually without breaking current `selective` artifacts.

```json
{
  "theoretical_id": "th_001",
  "core_category_candidates": [
    {
      "name": "旁观者介入决策的风险—责任权衡",
      "status": "candidate",
      "supporting_focused_code_ids": ["fc_002", "fc_003"]
    }
  ],
  "category_relations": [
    {
      "from": "平台特性",
      "to": "旁观者风险感知",
      "relation_type": "shapes",
      "relationship_statement": "平台匿名性和可见性会影响旁观者对介入风险的判断。",
      "evidence_status": "candidate"
    }
  ],
  "candidate_propositions": [
    "当旁观者感到介入可能带来反噬时，更可能选择沉默或低可见支持。"
  ],
  "process_model_notes": "How the categories form a process over time.",
  "tensions": [
    "Some respondents may remain silent because they see the event as irrelevant, not because they fear risk."
  ],
  "negative_cases": [],
  "recheck_notes": [
    {
      "target_layer": "focused",
      "target_id": "fc_001",
      "note": "平台特性 may need clearer dimensions separating anonymity, visibility, and reporting affordances."
    }
  ],
  "not_final_theory": true,
  "coder_version": "auto_or_human"
}
```

Theoretical coding should produce candidate integrations, not polished final theory. If support is thin, write `recheck_notes`; do not automatically modify open or focused human outputs.

## Migration Order

1. Keep current `open/axial/selective` commands and artifacts stable.
2. Use docs and comments to preserve the compatibility interpretation.
3. Add focused/theoretical target fields behind existing outputs only after tests define the expected behavior.
4. Update generators so `axial_label` stays category-like and mechanisms move into memo/relation fields.
5. Update selective/theoretical generation to emit candidate propositions, tensions, negative cases, and recheck notes.
6. Only consider CLI/file renaming after real interview workflows prove the new schema is stable.

## Non-Goals For Now

- Do not rename CLI commands.
- Do not rename existing Excel/JSON files.
- Do not auto-migrate existing workspace data.
- Do not introduce a review agent that rewrites formal outputs.
- Do not let recheck notes modify `open_human`, `focused_human`, `axial_human`, `selective_human`, or future `theoretical_human`.
