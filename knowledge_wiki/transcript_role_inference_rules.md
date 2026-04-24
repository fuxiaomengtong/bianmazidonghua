# Transcript Role Inference Rules

## Purpose

- Use the interview outline as a soft prior for transcript cleanup.
- Do not assume every outline question will appear in a real interview.
- Do not force respondent answers into fixed slots from the outline.
- Use outline signals only to improve ASR hints, interviewer-question detection, and human review focus.

## Current Strategy

- Treat the outline as advisory metadata, not as a script.
- Prefer preserving uncertain material for human review over forcing a brittle role split.

## Interviewer Cues

- Question punctuation, explicit question framing, and short prompts usually point to `访谈者`.
- Strong lexical overlap with an outline question can increase interviewer confidence, but only as a weak cue.
- Follow-up probes can still be interviewer turns even when they do not literally repeat the outline.

## Respondent Cues

- Longer explanatory sentences, first-person narration, reasons, hesitations, and retrospective sequences usually point to `被访谈者`.
- A line can answer the spirit of an outline question without repeating its wording.
- When the role is uncertain, preserve the material and leave final correction to transcript human review.

## Guardrails

- Outline matches are advisory only. They should not override obvious turn-taking evidence.
- If a transcript diverges from the outline, keep the divergence.
- Manual review should focus on low-confidence role switches, compressed follow-up questions, and fragmented respondent answers.

## Future Learning Hooks

- Capture recurrent human role corrections as transcript-layer few-shot examples later.
- Record stable mistakes such as short probes being mislabeled as respondent text.
- Keep this page generic in git; project-specific role lessons should be regenerated locally after real review work.
