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

Methodology transition:
Current CLI/file names still use `open`, `axial`, and `selective`. Interpret them as a compatibility layer:
- `open` = open coding.
- `axial` = focused coding plus axial analysis compatibility layer.
- `selective` = theoretical coding plus selective/core-storyline compatibility layer.
Do not bulk-rename commands or files yet. First preserve compatibility and add focused/theoretical schema fields gradually.

Current priority:
Run real interview ASR and transcript confirmation on the GPU / second computer, using `--outline-prior-strength weak` by default. Inspect `asr_raw`, `dialogue_auto`, `dialogue_auto_full`, `dialogue_auto_segments`, and `transcript_review_packet` before confirming transcripts.

Learning audit priority:
After each `diff-*`, inspect the generated `*_learning_review_packet_*.md` before editing and confirming the learning review spreadsheet. After `refresh-wiki`, inspect `knowledge_wiki/knowledge_change_preview.md`. After each coding generation, inspect `*_knowledge_influence_*.md/json` if you need to understand how wiki/few-shot knowledge influenced the draft.

Hard constraints:
- Do not commit local data, audio, Excel outputs, graphify outputs, or generated workspace state.
- Do not treat outline topic matches as speaker-role truth.
- Do not allow ASR prompts to rewrite, supplement, or normalize interview speech.
- Treat LLM transcript work as organizer work only: segment, judge role, add light punctuation, flag risks, and suggest ASR fixes without applying them. Never summarize, expand, theorize, or inject outline wording into respondent speech.
- Do not run open coding before transcript_human exists.
- Do not run axial coding before open_human exists.
- Do not run selective coding before axial_human exists.
- Do not let wiki/few-shot learn from unreviewed diff rows when learning review exists.
- Do not treat learning audit reports as a review mechanism for current outputs; they only support persistent knowledge intake and later influence tracing.
- Do not use mechanism propositions as code/category names. Put them in relationship, mechanism, candidate-proposition, or memo fields.

Before changing code:
Explain which layer you are touching and why.

Before finishing:
Run:
python -m unittest tests.test_enhancements
python cli.py lint-wiki
python cli.py doctor
git diff --check
```
