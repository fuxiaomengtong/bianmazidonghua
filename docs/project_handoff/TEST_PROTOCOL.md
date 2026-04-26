# Test Protocol

## Always Run Before Claiming Completion

```powershell
python -m unittest tests.test_enhancements
python cli.py lint-wiki
python cli.py doctor
git diff --check
```

## CLI Smoke Checks

For transcript ingest changes:

```powershell
python cli.py ingest-transcript --help
```

Confirm `--outline-prior-strength {off,weak,medium}` appears.

For batch transcription changes:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\batch-transcribe.ps1 `
  -AudioDir . `
  -OutlinePath README.md `
  -DryRun `
  -FilePattern "README.md" `
  -OutlinePriorStrength off
```

Confirm the dry-run command includes `--outline-prior-strength off`.

For learning audit changes:

```powershell
python -m unittest tests.test_enhancements.EnhancementTests.test_learning_review_packet_sorts_candidates_by_learning_risk
python -m unittest tests.test_enhancements.EnhancementTests.test_knowledge_change_preview_requires_human_learning_decision
python -m unittest tests.test_enhancements.EnhancementTests.test_knowledge_influence_report_records_context_and_open_candidates
```

Confirm audit reports are explanatory only: they must not modify current open, axial, or selective output files.

For methodology compatibility changes:

- Confirm no CLI command or artifact file name was renamed.
- Confirm docs explain `axial` as focused coding plus axial analysis compatibility, not pure axial coding.
- Confirm docs explain `selective` as theoretical coding plus core/storyline compatibility, not final theory.
- Confirm mechanism propositions are documented as memo/relationship/proposition content, not code names.
- Confirm `docs/architecture/coding_layers.md` is framed as a target schema draft, not a runtime migration.
- Confirm `docs/architecture/coding_layer_examples.md` includes open-to-focused examples, focused-to-theoretical examples, anti-examples, and rubrics.

## GPU Machine First-Day Checks

On the GPU computer, additionally run:

```powershell
nvidia-smi
python -c "from faster_whisper import WhisperModel; print('ok')"
python cli.py doctor
```

Then run one short audio file before any overnight batch.

## Expected Non-Source Outputs

These should normally remain untracked:

- `data/`
- `exports/`
- `graphify-out/`
- local audio files
- generated Excel files
- runtime wiki pages ignored by `.gitignore`
