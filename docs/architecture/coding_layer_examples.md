# Coding Layer Examples And Rubrics

This document gives examples and review rubrics for the method transition from:

```text
open coding -> focused coding -> theoretical coding
```

It is a design and training reference only. It does not change current CLI commands, runtime schemas, file names, or generator behavior.

## Example 1: Open To Focused

### Source Open Codes

These open codes stay close to transcript material:

```text
- 群聊中持续嘲讽某人
- 看到他被踢出群
- 担心自己也被牵连
- 私下提醒朋友不要继续跟风
```

### Better Focused Candidates

```text
- 群体排斥
- 旁观者风险感知
- 低可见支持
```

Why these are better:

- They aggregate multiple open codes.
- They are shorter and category-like.
- They remain connected to evidence.
- They do not pretend to be final propositions.

### Weak Focused Candidate

```text
- 匿名性降低旁观者介入责任感
```

Why this is weak as a focused code name:

- It is a mechanism proposition, not a category name.
- It already asserts a relationship and direction.
- It should be written as `relationship_statement`, `mechanism_memo`, or `candidate_proposition`.

Better split:

```json
{
  "focused_code_name": "匿名性",
  "mechanism_memo": "匿名性 may shape how respondents judge intervention responsibility.",
  "status": "candidate"
}
```

## Example 2: Focused To Theoretical

### Source Focused Codes

```text
- 群体排斥
- 旁观者风险感知
- 平台特性
- 低可见支持
```

### Better Theoretical Candidate

```json
{
  "core_category_candidate": "旁观者介入决策的风险—责任权衡",
  "category_relations": [
    {
      "from": "平台特性",
      "to": "旁观者风险感知",
      "relation_type": "shapes",
      "relationship_statement": "平台可见性、匿名性和传播速度会影响旁观者对介入风险的判断。",
      "evidence_status": "candidate"
    },
    {
      "from": "旁观者风险感知",
      "to": "低可见支持",
      "relation_type": "channels_action_toward",
      "relationship_statement": "当公开介入风险被感知为较高时，部分旁观者转向私下安慰、提醒或举报。",
      "evidence_status": "candidate"
    }
  ],
  "candidate_propositions": [
    "旁观者并非简单地帮助或不帮助，而是在群体压力、平台特征和自我保护之间进行风险—责任权衡。"
  ],
  "tensions": [
    "部分受访者可能不是因为风险而沉默，而是认为事件与自己无关。"
  ],
  "not_final_theory": true
}
```

Why this is better:

- It organizes focused codes into relations.
- It marks propositions as candidates.
- It preserves tensions.
- It does not claim final theory.

### Weak Theoretical Candidate

```text
网络匿名性决定旁观者行为。
```

Why this is weak:

- It is too deterministic.
- It erases platform differences, relationship context, and event stage.
- It ignores negative cases.
- It reads like a final conclusion rather than a candidate.

## Anti-Examples

### Anti-Example A: Open Code Too Abstract

```text
Bad open code: 平台特性
Better open code: 在匿名平台上更敢公开评论
```

Reason: open coding should stay close to material.

### Anti-Example B: Focused Code As Mechanism Sentence

```text
Bad focused code: 群体风向推动旁观者顺势参与
Better focused code: 群体风向
Mechanism memo: 群体风向 may push some bystanders toward alignment, silence, or low-risk participation.
```

Reason: focused code names can be concise categories; mechanisms belong in memo/relation fields.

### Anti-Example C: Theoretical Candidate As Final Theory

```text
Bad theoretical output: 网络欺凌旁观者行为由匿名性决定。
Better theoretical output: 匿名性 may be one condition shaping risk perception and responsibility judgment, but platform visibility, peer relation, and event stage may alter the pathway.
```

Reason: theoretical coding should preserve candidate status, tensions, and negative cases.

## Focused Coding Rubric

A focused coding candidate is stronger when it:

- Aggregates or compares multiple open codes.
- Has clear `source_open_code_ids` or equivalent traceable support.
- Is more analytically useful than a single open code.
- Is not so broad that it becomes a vague topic bucket.
- Is not a full mechanism proposition or causal sentence.
- Includes `why_focused`, dimensions, evidence count, and boundary notes.
- Keeps status as `candidate` until human-confirmed.

A focused coding candidate is weaker when it:

- Repeats one open code without added analytic value.
- Uses broad topic labels without evidence or dimensions.
- Collapses different processes into one bucket.
- Turns a relationship statement into a code name.
- Hides boundary conditions.

## Theoretical Coding Rubric

A theoretical coding candidate is stronger when it:

- Organizes focused codes into relationships or processes.
- Separates core category candidates from relationship statements.
- Marks propositions as candidates, not final conclusions.
- Includes supporting focused/open evidence.
- Preserves tensions, negative cases, and boundary conditions.
- Produces recheck notes when support is thin.
- Explains process, branching, or feedback over time.

A theoretical coding candidate is weaker when it:

- Only summarizes previous categories.
- Uses slogan-like or deterministic claims.
- Forces one final theory too early.
- Ignores negative cases or contradictory material.
- Hides uncertainty and does not generate recheck notes.

## Recheck Notes Rule

Later layers may suggest rechecking earlier layers, but they must not automatically modify human-confirmed artifacts.

Allowed:

```json
{
  "target_layer": "focused",
  "target_id": "fc_001",
  "note": "平台特性 needs clearer dimensions separating anonymity, visibility, and reporting mechanisms."
}
```

Not allowed:

```text
Automatically rewrite focused_human or open_human based on theoretical output.
```

Human review decides whether a recheck note leads to any formal revision.
