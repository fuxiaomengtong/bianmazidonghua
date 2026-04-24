# New Session Prompt

Use this at the start of a new Codex / ChatGPT / Trae session.

```text
You are helping continue the GTCoder project.

First read:
- AGENTS.md
- README.md
- docs/project_handoff/PROJECT_CONTEXT.md
- docs/project_handoff/CURRENT_STATUS.md
- docs/project_handoff/NEXT_ACTIONS.md
- docs/project_handoff/DESIGN_DECISIONS.md
- docs/project_handoff/TEST_PROTOCOL.md

Project summary:
GTCoder is a backend-first, human-led grounded theory coding workflow for interview materials. It must preserve auto/human/diff artifacts, enforce human confirmation gates, and keep the interview outline as a soft prior only.

Current priority:
Run real interview ASR and transcript confirmation on the GPU / second computer, using `--outline-prior-strength weak` by default. Inspect `asr_raw`, `dialogue_auto`, `dialogue_auto_full`, `dialogue_auto_segments`, and `transcript_review_packet` before confirming transcripts.

Hard constraints:
- Do not commit local data, audio, Excel outputs, graphify outputs, or generated workspace state.
- Do not treat outline topic matches as speaker-role truth.
- Do not allow ASR prompts to rewrite, supplement, or normalize interview speech.
- Treat LLM transcript work as organizer work only: segment, judge role, add light punctuation, flag risks, and suggest ASR fixes without applying them. Never summarize, expand, theorize, or inject outline wording into respondent speech.
- Do not run open coding before transcript_human exists.
- Do not run axial coding before open_human exists.
- Do not run selective coding before axial_human exists.
- Do not let wiki/few-shot learn from unreviewed diff rows when learning review exists.

Before changing code:
Explain which layer you are touching and why.

Before finishing:
Run:
python -m unittest tests.test_enhancements
python cli.py lint-wiki
python cli.py doctor
git diff --check
```
