# Design Decisions

## Human Confirmation Gates

Decision: every major stage keeps auto, human, and diff artifacts.

Reason: grounded theory coding needs traceability and human judgment. Auto outputs reduce labor but do not become trusted data until confirmed.

## Methodology Compatibility Before Renaming

Decision: keep current engineering names `open`, `axial`, and `selective` for CLI/file compatibility, but document the method direction as `open coding -> focused coding -> theoretical coding`.

Reason: immediately renaming commands and artifacts would touch CLI commands, file names, tests, wiki refresh, audit packets, and user habits. The safer transition is to clarify meaning first, then add schema fields gradually.

Compatibility:

- `open` remains open coding.
- `axial` is currently the focused coding plus axial analysis compatibility layer.
- `selective` is currently the theoretical coding plus selective/core-storyline compatibility layer.

## Mechanism Propositions Are Not Code Names

Decision: do not use mechanism propositions such as "anonymity lowers bystander intervention responsibility" as `axial_label`, focused code name, or category name.

Reason: propositions express relationships between categories. They belong in relation-oriented fields such as `relationship_statement`, `mechanism_memo`, `candidate_proposition`, or the current memo fields (`mechanism_summary`, `process_model_notes`, `integration_rationale`) until dedicated schema fields are added.

Acceptable category names can be concise, such as "platform features", only when the row also records dimensions, evidence, boundaries, and relationship notes.

## Outline As Soft Prior

Decision: the interview outline can guide ASR hints, role metadata, and review packets, but it cannot overwrite audio evidence or transcript content.

Reason: real semi-structured interviews do not follow every outline question. Strong prompts can cause outline-induced ASR hallucination or over-normalized questions.

## Default Outline Prior Is Weak

Decision: `outline_prior_strength` defaults to `weak`.

Reason: weak mode keeps domain terms available while avoiding full outline questions in the ASR prompt. `medium` remains an explicit opt-in for controlled comparison.

## Transcript Review Packet Before Transcript Diff

Decision: generate `*_transcript_review_packet.md` now, defer full transcript diff/learning review.

Reason: the immediate bottleneck is human transcript confirmation on the GPU machine. Review packets lower review cost without introducing a heavier learning loop too early.

## Transcript Organizer, Not Rewriter

Decision: transcript preprocessing uses an organizer contract, not a rewrite contract. It writes `*_dialogue_auto_full.md`, `*_dialogue_auto_segments.json`, and `*_transcript_review_packet.md`.

Reason: LLMs are useful for segmentation, role judgment, and risk marking, but they must not summarize, expand, theorize, normalize oral speech, or inject outline wording into respondent speech. `asr_text` is preserved as source wording; suspected corrections stay in `asr_suggestions` with `applied: false` until human confirmation.

## Diff Is Not Automatically Learning

Decision: open/axial/selective diffs generate learning review drafts, and only human-approved rows become stable few-shot/style anchors.

Reason: not every human edit is a reusable rule. Some edits are local, uncertain, or need explanation.

## Learning Audit Is Not Output Review

Decision: learning audit files (`learning_review_packet.md`, `knowledge_change_preview.md`, and `knowledge_influence_report.md/json`) explain candidate learning, wiki changes, and knowledge influence, but they do not modify current open/axial/selective outputs.

Reason: the project intentionally avoids returning to a heavy review-agent loop. The audit layer exists so humans can decide what enters persistent knowledge and detect possible overfit or scope drift before it affects later rounds.

## Wiki As Comparative Memo Layer

Decision: the wiki is not only style rules; it includes cross-interview comparisons, category evolution memos, negative cases, saturation tracking, and researcher decisions.

Reason: across multiple real interviews, grounded theory work needs memoing and comparison, not just final code generation.

## No Heavy Diarization Yet

Decision: do not add speaker diarization at this stage.

Reason: the current need is safer ASR and lower-cost human transcript confirmation. Diarization can be evaluated later if role errors remain expensive.
