# Design Decisions

## Human Confirmation Gates

Decision: every major stage keeps auto, human, and diff artifacts.

Reason: grounded theory coding needs traceability and human judgment. Auto outputs reduce labor but do not become trusted data until confirmed.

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

## Wiki As Comparative Memo Layer

Decision: the wiki is not only style rules; it includes cross-interview comparisons, category evolution memos, negative cases, saturation tracking, and researcher decisions.

Reason: across multiple real interviews, grounded theory work needs memoing and comparison, not just final code generation.

## No Heavy Diarization Yet

Decision: do not add speaker diarization at this stage.

Reason: the current need is safer ASR and lower-cost human transcript confirmation. Diarization can be evaluated later if role errors remain expensive.
