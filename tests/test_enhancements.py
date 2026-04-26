from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gtcoder.paths import AppPaths
from gtcoder.storage import IndexStore, copy_into_workspace, save_json


class EnhancementTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.paths = AppPaths.from_root(self.root)
        self.paths.ensure()
        self.store = IndexStore(self.paths)
        self.store.init_indexes()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_init_indexes_creates_project_manifest_and_run_state(self) -> None:
        manifest_path = self.paths.project_manifest_path()
        run_state_path = self.paths.run_state_path()

        self.assertTrue(manifest_path.exists())
        self.assertTrue(run_state_path.exists())

        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        run_state = json.loads(run_state_path.read_text(encoding="utf-8"))

        self.assertEqual(manifest["project_name"], "GTCoder")
        self.assertEqual(manifest["workflow_mode"], "human_led_simplified")
        self.assertEqual(run_state["current_stage"], "transcript_ingest")
        self.assertFalse(run_state["gates"]["selective_generation_ready"])

    def test_build_run_state_summarizes_real_stage_coverage(self) -> None:
        from gtcoder.state import build_run_state

        interview_dir = self.paths.interview_dir("interview_001")
        interview_dir.mkdir(parents=True, exist_ok=True)
        round_dir = self.paths.round_dir("round1")
        round_dir.mkdir(parents=True, exist_ok=True)

        transcript_human = interview_dir / "interview_001_dialogue_human.txt"
        open_human = interview_dir / "interview_001_open_human.xlsx"
        open_diff = interview_dir / "open_diff_interview_001.xlsx"
        axial_human = round_dir / "axial_codes_human_round1.xlsx"
        axial_diff = round_dir / "axial_diff_round1.xlsx"
        selective_human = round_dir / "selective_codes_human_round1.xlsx"
        selective_diff = round_dir / "selective_diff_round1.xlsx"

        for path in (
            transcript_human,
            open_human,
            open_diff,
            axial_human,
            axial_diff,
            selective_human,
            selective_diff,
        ):
            path.write_text("placeholder", encoding="utf-8")

        self.store.save_transcripts(
            [
                {
                    "interview_id": "interview_001",
                    "dialogue_auto_path": str(interview_dir / "interview_001_dialogue_auto.txt"),
                    "dialogue_human_path": str(transcript_human),
                    "transcript_human_confirmed": True,
                }
            ]
        )
        self.store.save_open_codes(
            [
                {
                    "interview_id": "interview_001",
                    "open_auto_path": str(interview_dir / "interview_001_open_auto.xlsx"),
                    "open_human_path": str(open_human),
                    "open_diff_path": str(open_diff),
                    "open_codes_human_confirmed": True,
                }
            ]
        )
        self.store.save_axial_codes(
            [
                {
                    "round_id": "round1",
                    "axial_auto_path": str(round_dir / "axial_codes_auto_round1.xlsx"),
                    "axial_human_path": str(axial_human),
                    "axial_diff_path": str(axial_diff),
                    "axial_codes_human_confirmed": True,
                }
            ]
        )
        self.store.save_selective_codes(
            [
                {
                    "round_id": "round1",
                    "selective_auto_path": str(round_dir / "selective_codes_auto_round1.xlsx"),
                    "selective_summary_path": str(round_dir / "selective_storyline_auto_round1.md"),
                    "selective_human_path": str(selective_human),
                    "selective_diff_path": str(selective_diff),
                    "selective_started": True,
                    "selective_codes_human_confirmed": True,
                }
            ]
        )

        run_state = build_run_state(self.paths, self.store)

        self.assertEqual(run_state["current_stage"], "closed_loop_complete")
        self.assertTrue(run_state["gates"]["open_generation_ready"])
        self.assertTrue(run_state["gates"]["axial_generation_ready"])
        self.assertTrue(run_state["gates"]["selective_generation_ready"])
        self.assertTrue(run_state["gates"]["selective_diff_complete"])
        self.assertEqual(run_state["coverage"]["transcripts"]["confirmed"], 1)
        self.assertEqual(run_state["coverage"]["selective"]["human_confirmed_rounds"], 1)

    def test_build_run_state_tracks_latest_confirmed_rounds_and_stale_selective(self) -> None:
        from gtcoder.state import build_run_state

        interview_dir = self.paths.interview_dir("interview_001")
        interview_dir.mkdir(parents=True, exist_ok=True)
        round1_dir = self.paths.round_dir("round1")
        round2_dir = self.paths.round_dir("round2")
        round1_dir.mkdir(parents=True, exist_ok=True)
        round2_dir.mkdir(parents=True, exist_ok=True)

        transcript_human = interview_dir / "interview_001_dialogue_human.txt"
        open_human = interview_dir / "interview_001_open_human.xlsx"
        axial1_human = round1_dir / "axial_codes_human_round1.xlsx"
        axial2_human = round2_dir / "axial_codes_human_round2.xlsx"
        selective1_human = round1_dir / "selective_codes_human_round1.xlsx"
        selective1_diff = round1_dir / "selective_diff_round1.xlsx"

        for path in (transcript_human, open_human, axial1_human, axial2_human, selective1_human, selective1_diff):
            path.write_text("placeholder", encoding="utf-8")

        self.store.save_transcripts(
            [
                {
                    "interview_id": "interview_001",
                    "dialogue_auto_path": str(interview_dir / "interview_001_dialogue_auto.txt"),
                    "dialogue_human_path": str(transcript_human),
                    "transcript_human_confirmed": True,
                }
            ]
        )
        self.store.save_open_codes(
            [
                {
                    "interview_id": "interview_001",
                    "open_auto_path": str(interview_dir / "interview_001_open_auto.xlsx"),
                    "open_human_path": str(open_human),
                    "open_diff_path": str(interview_dir / "open_diff_interview_001.xlsx"),
                    "open_codes_human_confirmed": True,
                }
            ]
        )
        self.store.save_axial_codes(
            [
                {
                    "round_id": "round1",
                    "axial_auto_path": str(round1_dir / "axial_codes_auto_round1.xlsx"),
                    "axial_human_path": str(axial1_human),
                    "axial_diff_path": str(round1_dir / "axial_diff_round1.xlsx"),
                    "axial_codes_human_confirmed": True,
                },
                {
                    "round_id": "round2",
                    "axial_auto_path": str(round2_dir / "axial_codes_auto_round2.xlsx"),
                    "axial_human_path": str(axial2_human),
                    "axial_diff_path": str(round2_dir / "axial_diff_round2.xlsx"),
                    "axial_codes_human_confirmed": True,
                },
            ]
        )
        self.store.save_selective_codes(
            [
                {
                    "round_id": "round1",
                    "selective_auto_path": str(round1_dir / "selective_codes_auto_round1.xlsx"),
                    "selective_summary_path": str(round1_dir / "selective_storyline_auto_round1.md"),
                    "selective_human_path": str(selective1_human),
                    "selective_diff_path": str(selective1_diff),
                    "selective_started": True,
                    "selective_codes_human_confirmed": True,
                    "source_axial_round_id": "round1",
                    "source_axial_human_path": str(axial1_human),
                }
            ]
        )

        run_state = build_run_state(self.paths, self.store)

        self.assertEqual(run_state["artifacts"]["latest_confirmed_axial_round_id"], "round2")
        self.assertEqual(run_state["artifacts"]["latest_confirmed_selective_round_id"], "round1")
        self.assertEqual(run_state["stale_dependencies"]["selective_round_ids"], ["round1"])

    def test_build_run_state_excludes_nonstudy_rows_and_reports_missing_artifacts(self) -> None:
        from gtcoder.state import build_run_state

        self.store.save_transcripts(
            [
                {
                    "interview_id": "audio_test_001",
                    "dialogue_auto_path": str(self.paths.interview_dir("audio_test_001") / "auto.txt"),
                    "dialogue_human_path": str(self.paths.interview_dir("audio_test_001") / "human.txt"),
                    "transcript_human_confirmed": True,
                    "study_included": False,
                },
            ]
        )
        self.store.save_open_codes(
            [
                {
                    "interview_id": "audio_test_001",
                    "open_auto_path": str(self.paths.interview_dir("audio_test_001") / "open_auto.xlsx"),
                    "open_human_path": "",
                    "open_diff_path": "",
                    "open_codes_human_confirmed": False,
                    "study_included": False,
                },
            ]
        )
        self.store.save_missing_artifacts(
            [
                {
                    "artifact_id": "study_transcript_001",
                    "stage": "transcript",
                    "status": "missing",
                    "reason": "first real interview still missing",
                    "expected_artifact": "human-confirmed transcript",
                    "next_action": "ingest when available",
                }
            ]
        )

        run_state = build_run_state(self.paths, self.store)

        self.assertEqual(run_state["current_stage"], "awaiting_real_transcripts")
        self.assertEqual(run_state["coverage"]["transcripts"]["total"], 0)
        self.assertEqual(run_state["coverage"]["open"]["total"], 0)
        self.assertEqual(run_state["coverage"]["study_scope"]["excluded_transcripts"], 1)
        self.assertEqual(run_state["coverage"]["study_scope"]["excluded_open"], 1)
        self.assertEqual(run_state["coverage"]["study_scope"]["missing_artifacts"], 1)
        self.assertEqual(run_state["artifacts"]["missing_artifact_ids"], ["study_transcript_001"])
        self.assertEqual(run_state["coverage"]["demo_scope"]["axial_rounds"], 0)

    def test_build_run_state_tracks_outline_guidance_metadata(self) -> None:
        from gtcoder.state import build_run_state

        interview_dir = self.paths.interview_dir("interview_001")
        interview_dir.mkdir(parents=True, exist_ok=True)
        outline_structured = interview_dir / "interview_001_outline_structured.json"
        outline_structured.write_text("{}", encoding="utf-8")

        self.store.save_transcripts(
            [
                {
                    "interview_id": "interview_001",
                    "dialogue_auto_path": str(interview_dir / "interview_001_dialogue_auto.txt"),
                    "dialogue_human_path": "",
                    "transcript_human_confirmed": False,
                    "outline_path": str(interview_dir / "interview_001_outline.docx"),
                    "outline_structured_path": str(outline_structured),
                    "outline_attached": True,
                    "outline_guided_asr_used": True,
                    "outline_guided_dialogue_used": True,
                    "role_inference_status": "outline_guided",
                }
            ]
        )

        run_state = build_run_state(self.paths, self.store)

        self.assertEqual(run_state["coverage"]["transcript_guidance"]["outlines_attached"], 1)
        self.assertEqual(run_state["coverage"]["transcript_guidance"]["outline_guided_dialogue"], 1)
        self.assertEqual(run_state["coverage"]["transcript_guidance"]["outline_guided_asr"], 1)
        self.assertEqual(run_state["coverage"]["transcript_guidance"]["role_inference_ready"], 1)

    def test_project_doctor_ignores_excluded_nonstudy_open_for_axial_gate(self) -> None:
        from gtcoder.doctor import run_project_doctor

        self.store.save_transcripts(
            [
                {
                    "interview_id": "interview_001",
                    "dialogue_auto_path": str(self.paths.interview_dir("interview_001") / "auto.txt"),
                    "dialogue_human_path": str(self.paths.interview_dir("interview_001") / "human.txt"),
                    "transcript_human_confirmed": True,
                    "study_included": False,
                }
            ]
        )
        self.store.save_open_codes(
            [
                {
                    "interview_id": "interview_001",
                    "open_auto_path": str(self.paths.interview_dir("interview_001") / "open_auto.xlsx"),
                    "open_human_path": str(self.paths.interview_dir("interview_001") / "open_human.xlsx"),
                    "open_diff_path": str(self.paths.interview_dir("interview_001") / "open_diff.xlsx"),
                    "open_codes_human_confirmed": True,
                    "study_included": False,
                },
                {
                    "interview_id": "audio_test_001",
                    "open_auto_path": str(self.paths.interview_dir("audio_test_001") / "open_auto.xlsx"),
                    "open_human_path": "",
                    "open_diff_path": "",
                    "open_codes_human_confirmed": False,
                    "study_included": False,
                },
            ]
        )
        self.store.save_axial_codes(
            [
                {
                    "round_id": "round1",
                    "axial_auto_path": str(self.paths.round_dir("round1") / "axial_auto.xlsx"),
                    "axial_human_path": str(self.paths.round_dir("round1") / "axial_human.xlsx"),
                    "axial_diff_path": str(self.paths.round_dir("round1") / "axial_diff.xlsx"),
                    "axial_codes_human_confirmed": True,
                }
            ]
        )
        self.store.save_missing_artifacts(
            [
                {
                    "artifact_id": "study_transcript_001",
                    "stage": "transcript",
                    "status": "missing",
                    "reason": "first real interview still missing",
                    "expected_artifact": "human-confirmed transcript",
                    "next_action": "ingest when available",
                }
            ]
        )
        self.paths.wiki_index_path().write_text("# Knowledge Wiki\n", encoding="utf-8")

        findings = run_project_doctor(self.paths, self.store)
        messages = [item["message"] for item in findings]

        self.assertFalse(any("some open coding remains unconfirmed" in message for message in messages))
        self.assertTrue(any("missing required artifact `study_transcript_001`" in message for message in messages))
        self.assertTrue(any("no real study transcripts are currently ingested" in message for message in messages))

    def test_project_doctor_flags_missing_outline_structured_and_role_inference(self) -> None:
        from gtcoder.doctor import run_project_doctor

        interview_dir = self.paths.interview_dir("interview_001")
        interview_dir.mkdir(parents=True, exist_ok=True)
        (interview_dir / "interview_001_dialogue_auto.txt").write_text("访谈者：你怎么看？\n", encoding="utf-8")

        self.store.save_transcripts(
            [
                {
                    "interview_id": "interview_001",
                    "dialogue_auto_path": str(interview_dir / "interview_001_dialogue_auto.txt"),
                    "dialogue_human_path": "",
                    "transcript_human_confirmed": False,
                    "outline_path": str(interview_dir / "interview_001_outline.docx"),
                    "outline_structured_path": str(interview_dir / "interview_001_outline_structured.json"),
                    "outline_attached": True,
                    "outline_guided_dialogue_used": False,
                    "role_inference_status": "",
                }
            ]
        )
        self.paths.wiki_index_path().write_text("# Knowledge Wiki\n", encoding="utf-8")

        findings = run_project_doctor(self.paths, self.store)
        messages = [item["message"] for item in findings]

        self.assertTrue(any("missing its structured outline file" in message for message in messages))
        self.assertTrue(any("does not have role inference metadata yet" in message for message in messages))

    def test_parse_outline_text_builds_structured_questions(self) -> None:
        from gtcoder.outline import parse_outline_text

        payload = parse_outline_text(
            "一、热身\n"
            "1. 你平时主要用哪些平台？\n"
            "2. 你在匿名环境里会不会更敢说话？\n"
            "三、补充\n"
            "如果看到同学被挂，你一般会怎么做？\n"
        )

        self.assertEqual(len(payload["questions"]), 3)
        self.assertIn("平台", payload["keyword_lexicon"])
        self.assertEqual(payload["questions"][0]["question_id"], "Q001")
        self.assertIn("你平时主要用哪些平台", payload["questions"][0]["question_text"])

    def test_build_asr_hints_from_outline_payload(self) -> None:
        from gtcoder.asr import build_asr_hints

        payload = {
            "questions": [
                {
                    "question_id": "Q001",
                    "question_text": "你平时主要用哪些平台？",
                    "keywords": ["平台", "QQ", "班级群"],
                    "expected_answer_focus": "平台经历",
                },
                {
                    "question_id": "Q002",
                    "question_text": "如果看到同学被挂，你一般会怎么做？",
                    "keywords": ["同学", "被挂", "私信"],
                    "expected_answer_focus": "旁观应对",
                },
            ],
            "keyword_lexicon": ["平台", "QQ", "班级群", "同学", "被挂", "私信"],
        }

        hints = build_asr_hints(payload, prior_strength="medium")

        self.assertIn("访谈围绕这些问题展开", hints["initial_prompt"])
        self.assertIn("你平时主要用哪些平台", hints["initial_prompt"])
        self.assertIn("QQ", hints["hotwords"])
        self.assertIn("被挂", hints["hotwords"])

    def test_build_asr_hints_weak_prior_avoids_full_outline_questions(self) -> None:
        from gtcoder.asr import build_asr_hints

        payload = {
            "questions": [
                {
                    "question_id": "Q001",
                    "question_text": "你平时主要用哪些平台？",
                    "keywords": ["平台", "QQ", "班级群"],
                    "expected_answer_focus": "平台经验",
                }
            ],
            "keyword_lexicon": ["平台", "QQ", "班级群"],
        }

        hints = build_asr_hints(payload, prior_strength="weak")

        self.assertIn("不要补全", hints["initial_prompt"])
        self.assertNotIn("你平时主要用哪些平台", hints["initial_prompt"])
        self.assertIn("QQ", hints["hotwords"])

    def test_build_asr_hints_can_disable_outline_prior(self) -> None:
        from gtcoder.asr import build_asr_hints

        hints = build_asr_hints({"keyword_lexicon": ["QQ"], "questions": []}, prior_strength="off")

        self.assertEqual(hints, {"initial_prompt": "", "hotwords": ""})

    def test_preserve_existing_transcript_context_keeps_outline_metadata(self) -> None:
        from gtcoder.main import _preserve_existing_transcript_context

        existing = {
            "interview_id": "study_001",
            "outline_path": "D:/workspace/study_001/outline.docx",
            "outline_structured_path": "D:/workspace/study_001/outline.json",
            "outline_attached": True,
            "study_included": True,
        }
        transcript_item = {
            "interview_id": "study_001",
            "outline_path": "",
            "outline_structured_path": "",
            "outline_attached": False,
            "raw_input_type": "audio",
            "study_included": True,
        }

        merged = _preserve_existing_transcript_context(existing, transcript_item)

        self.assertEqual(merged["outline_path"], existing["outline_path"])
        self.assertEqual(merged["outline_structured_path"], existing["outline_structured_path"])
        self.assertTrue(merged["outline_attached"])

    def test_normalize_dialogue_uses_outline_to_score_roles(self) -> None:
        from gtcoder.dialogue import normalize_dialogue

        outline_payload = {
            "questions": [
                {
                    "question_id": "Q001",
                    "question_text": "你平时主要用哪些平台？",
                    "keywords": ["平台"],
                    "expected_answer_focus": "平台使用经历",
                },
                {
                    "question_id": "Q002",
                    "question_text": "如果看到同学被挂，你一般会怎么做？",
                    "keywords": ["同学", "被挂", "怎么做"],
                    "expected_answer_focus": "旁观处置方式",
                },
            ],
            "keyword_lexicon": ["平台", "同学", "被挂", "怎么做"],
        }

        dialogue_text, segments = normalize_dialogue(
            "你平时主要用哪些平台？\n"
            "我平时主要用QQ和小红书，有时候也会看班级群。\n"
            "如果看到同学被挂，你一般会怎么做？\n"
            "我可能先看大家怎么说，再决定要不要私下安慰她。",
            outline_payload=outline_payload,
            return_metadata=True,
        )

        self.assertIn("访谈者：你平时主要用哪些平台？", dialogue_text)
        self.assertIn("被访谈者：我平时主要用QQ和小红书", dialogue_text)
        self.assertEqual(segments[0]["speaker_role"], "访谈者")
        self.assertEqual(segments[1]["speaker_role"], "被访谈者")
        self.assertEqual(segments[0]["matched_outline_topic"], "Q001")
        self.assertEqual(segments[2]["matched_outline_topic"], "Q002")

    def test_build_transcript_review_packet_flags_low_confidence_and_outline_matches(self) -> None:
        from gtcoder.dialogue import build_transcript_review_packet

        packet = build_transcript_review_packet(
            "study_001",
            [
                {
                    "speaker_role": "访谈者",
                    "raw_text": "你当时怎么看？",
                    "role_confidence": 0.62,
                    "role_reason": "outline_question_match",
                    "matched_outline_topic": "Q002",
                    "outline_topic_score": 2.0,
                },
                {
                    "speaker_role": "被访谈者",
                    "raw_text": "我觉得他们一直在群里说这个事。",
                    "role_confidence": 0.9,
                    "role_reason": "answer_prefix",
                    "matched_outline_topic": "",
                    "outline_topic_score": 0.0,
                },
            ],
        )

        self.assertIn("Transcript Review Packet: study_001", packet)
        self.assertIn("Low Confidence Role Checks", packet)
        self.assertIn("Outline-Matched Checks", packet)
        self.assertIn("Q002", packet)

    def test_transcript_organizer_payload_preserves_raw_and_flags_review_risks(self) -> None:
        from gtcoder.dialogue import build_transcript_organizer_payload, infer_dialogue_segments

        segments = infer_dialogue_segments(
            "你刚刚问我有没有经历过，我觉得是有的。\n"
            "我觉得当时他们在群里一直说他。\n"
        )

        payload = build_transcript_organizer_payload(
            "study_001",
            segments,
            outline_prior_strength="weak",
        )

        self.assertEqual(payload["metadata"]["organizer_contract_version"], "v1")
        self.assertEqual(payload["metadata"]["organizer_method"], "heuristic_fallback")
        self.assertEqual(payload["metadata"]["raw_preservation_mode"], "strict")
        first_segment = payload["segments"][0]
        self.assertEqual(first_segment["segment_id"], "seg_001")
        self.assertEqual(first_segment["asr_text"], "你刚刚问我有没有经历过，我觉得是有的。")
        self.assertEqual(first_segment["clean_text"], "你刚刚问我有没有经历过，我觉得是有的。")
        self.assertIn("possible_interviewee_restates_question", first_segment["risk_flags"])
        self.assertTrue(first_segment["needs_human_review"])
        self.assertEqual(first_segment["review_reason"], first_segment["risk_flags"])

    def test_transcript_review_packet_uses_risk_flags_not_full_transcript(self) -> None:
        from gtcoder.dialogue import build_transcript_review_packet

        packet = build_transcript_review_packet(
            "study_001",
            [
                {
                    "segment_id": "seg_001",
                    "speaker_role": "被访谈者",
                    "asr_text": "你刚刚问我有没有经历过，我觉得是有的。",
                    "clean_text": "你刚刚问我有没有经历过，我觉得是有的。",
                    "role_confidence": 0.86,
                    "role_reason": "answer_prefix",
                    "matched_outline_topic": "",
                    "outline_topic_score": 0.0,
                    "risk_flags": ["possible_interviewee_restates_question"],
                    "needs_human_review": True,
                },
                {
                    "segment_id": "seg_002",
                    "speaker_role": "被访谈者",
                    "asr_text": "我觉得当时他们在群里一直说他。",
                    "clean_text": "我觉得当时他们在群里一直说他。",
                    "role_confidence": 0.91,
                    "role_reason": "answer_prefix",
                    "matched_outline_topic": "",
                    "outline_topic_score": 0.0,
                    "risk_flags": [],
                    "needs_human_review": False,
                },
            ],
        )

        self.assertIn("possible_interviewee_restates_question", packet)
        self.assertIn("你刚刚问我有没有经历过", packet)
        self.assertNotIn("我觉得当时他们在群里一直说他。", packet)

    def test_dialogue_auto_full_markdown_keeps_complete_machine_view(self) -> None:
        from gtcoder.dialogue import build_dialogue_auto_full_markdown, build_transcript_organizer_payload

        payload = build_transcript_organizer_payload(
            "study_001",
            [
                {
                    "speaker_role": "访谈者",
                    "raw_text": "那你当时怎么看？",
                    "role_confidence": 0.92,
                    "role_reason": "question_form",
                    "matched_outline_topic": "Q001",
                    "outline_topic_score": 0.4,
                }
            ],
            outline_prior_strength="weak",
        )

        markdown = build_dialogue_auto_full_markdown(payload)

        self.assertIn("Dialogue Auto Full: study_001", markdown)
        self.assertIn("seg_001", markdown)
        self.assertIn("ASR: 那你当时怎么看？", markdown)
        self.assertIn("Clean: 那你当时怎么看？", markdown)

    def test_backfill_transcript_role_metadata_updates_legacy_rows(self) -> None:
        from gtcoder.main import backfill_transcript_guidance

        interview_dir = self.paths.interview_dir("interview_001")
        interview_dir.mkdir(parents=True, exist_ok=True)
        dialogue_auto = interview_dir / "interview_001_dialogue_auto.txt"
        dialogue_auto.write_text(
            "你平时主要用哪些平台？\n"
            "我平时主要用QQ和班级群。\n",
            encoding="utf-8",
        )
        self.store.save_transcripts(
            [
                {
                    "interview_id": "interview_001",
                    "raw_input_type": "text",
                    "raw_file_path": str(interview_dir / "sample.txt"),
                    "dialogue_auto_path": str(dialogue_auto),
                    "dialogue_auto_segments_path": "",
                    "dialogue_human_path": "",
                    "transcript_human_confirmed": False,
                    "role_inference_status": "",
                    "outline_attached": False,
                    "outline_guided_dialogue_used": False,
                }
            ]
        )

        updated = backfill_transcript_guidance(self.paths, self.store, interview_id="interview_001")

        self.assertEqual(updated, 1)
        transcript = self.store.transcripts()[0]
        self.assertEqual(transcript["role_inference_status"], "heuristic_only")
        self.assertTrue(Path(transcript["dialogue_auto_segments_path"]).exists())
        self.assertTrue(Path(transcript["dialogue_auto_full_path"]).exists())
        segment_payload = json.loads(Path(transcript["dialogue_auto_segments_path"]).read_text(encoding="utf-8"))
        self.assertEqual(segment_payload["metadata"]["organizer_contract_version"], "v1")
        self.assertIn("segments", segment_payload)

    def test_refresh_state_files_backfills_missing_state_files_for_legacy_workspace(self) -> None:
        from gtcoder.state import refresh_state_files

        self.paths.project_manifest_path().unlink()
        self.paths.run_state_path().unlink()

        refreshed = refresh_state_files(self.paths, self.store)

        self.assertTrue(self.paths.project_manifest_path().exists())
        self.assertTrue(self.paths.run_state_path().exists())
        self.assertEqual(refreshed["run_state"]["current_stage"], "transcript_ingest")

    def test_build_stage_style_context_extracts_rules_and_examples(self) -> None:
        from gtcoder.coding import generate_open_rows
        from gtcoder.style import build_stage_style_context

        self.paths.open_style_rules_path().write_text(
            "# Open Coding Style Rules\n\n"
            "## New Rules This Round\n\n"
            "- 遇到平台线索时保留情境条件。\n"
            "- 优先保留犹豫和行动张力。\n",
            encoding="utf-8",
        )
        interview_dir = self.paths.interview_dir("interview_001")
        interview_dir.mkdir(parents=True, exist_ok=True)
        diff_json = interview_dir / "open_diff_interview_001.json"
        save_json(
            diff_json,
            [
                {
                    "segment_id": "interview_001_SEG001",
                    "raw_text": "我在群里看到匿名评论时更犹豫。",
                    "auto_open_code": "感到犹豫",
                    "human_open_code": "在匿名群聊里因风险感上升而犹豫是否介入",
                    "changed_flag": True,
                    "change_note": "",
                }
            ],
        )
        self.store.save_open_codes(
            [
                {
                    "interview_id": "interview_001",
                    "open_auto_path": str(interview_dir / "interview_001_open_auto.xlsx"),
                    "open_human_path": str(interview_dir / "interview_001_open_human.xlsx"),
                    "open_diff_path": str(interview_dir / "open_diff_interview_001.xlsx"),
                    "open_codes_human_confirmed": True,
                }
            ]
        )

        context = build_stage_style_context("open", self.paths, self.store)

        self.assertEqual(context.stage, "open")
        self.assertGreaterEqual(len(context.rules), 2)
        self.assertEqual(context.examples[0].preferred_label, "在匿名群聊里因风险感上升而犹豫是否介入")
        self.assertIn("preserve_context", context.signals)
        self.assertIn("preserve_tension", context.signals)

        rows = generate_open_rows(
            "interview_001",
            [{"speaker_role": "被访谈者", "raw_text": "我在群里看到匿名评论时更犹豫。"}],
            [],
            style_context=context,
        )
        self.assertEqual(rows[0]["open_code_label"], "在匿名群聊里因风险感上升而犹豫是否介入")
        self.assertIn("few-shot", rows[0]["open_code_notes"])
        self.assertIn("style", rows[0]["coder_version"])

    def test_query_and_lint_wiki(self) -> None:
        from gtcoder.wiki_utils import lint_wiki, query_wiki

        self.paths.open_style_rules_path().write_text(
            "# Open Coding Style Rules\n\n"
            "## Current Preference\n\n"
            "- 保留情境。\n\n"
            "## New Rules This Round\n\n"
            "- 不要过早摘要化。\n",
            encoding="utf-8",
        )
        self.paths.axial_style_rules_path().write_text("# Axial Coding Style Rules\n", encoding="utf-8")
        self.paths.selective_style_rules_path().write_text("# Selective Coding Style Rules\n", encoding="utf-8")
        self.paths.storyline_candidates_path().write_text("# Current Storyline Candidates\n", encoding="utf-8")
        self.paths.boundary_cases_path().write_text("# Boundary Cases\n", encoding="utf-8")
        self.paths.counterexamples_path().write_text("# Counterexamples\n", encoding="utf-8")
        (self.paths.wiki_dir / "transcript_role_inference_rules.md").write_text(
            "# Transcript Role Inference Rules\n\n## Current Strategy\n",
            encoding="utf-8",
        )
        self.paths.wiki_index_path().write_text("# Knowledge Wiki\n", encoding="utf-8")
        self.paths.wiki_log_path().write_text("# Project Log\n", encoding="utf-8")
        self.paths.missing_artifacts_wiki_path().write_text("# Missing Artifacts\n", encoding="utf-8")

        hits = query_wiki(self.paths, "摘要化")
        issues = lint_wiki(self.paths)

        self.assertEqual(hits[0]["page"], "open_coding_style_rules.md")
        self.assertTrue(any("missing heading" in issue["message"] for issue in issues))

    def test_refresh_transcript_role_rules_writes_outline_anchors(self) -> None:
        from gtcoder.wiki import initialize_wiki, refresh_transcript_role_rules

        save_json(
            self.paths.inputs_dir / "outline_source_structured.json",
            {
                "question_count": 2,
                "questions": [
                    {
                        "question_id": "Q001",
                        "question_text": "你最开始是从哪里知道这件事的？",
                        "keywords": ["最开始", "哪里知道", "这件事"],
                        "expected_answer_focus": "事件进入路径",
                    },
                    {
                        "question_id": "Q002",
                        "question_text": "如果看到同学被挂，你一般会怎么做？",
                        "keywords": ["同学", "被挂", "怎么做"],
                        "expected_answer_focus": "旁观行为分流",
                    },
                ],
                "keyword_lexicon": ["最开始", "哪里知道", "这件事", "同学", "被挂", "怎么做"],
                "source_path": "data/inputs/outline_source.docx",
            },
        )
        self.store.save_transcripts(
            [
                {
                    "interview_id": "demo_001",
                    "dialogue_auto_path": str(self.paths.interview_dir("demo_001") / "demo_001_dialogue_auto.txt"),
                    "dialogue_human_path": "",
                    "transcript_human_confirmed": False,
                    "outline_guided_dialogue_used": True,
                    "role_inference_status": "outline_guided",
                    "study_included": False,
                }
            ]
        )

        initialize_wiki(self.paths)
        refresh_transcript_role_rules(self.paths, self.store)
        text = (self.paths.wiki_dir / "transcript_role_inference_rules.md").read_text(encoding="utf-8")

        self.assertIn("Current Outline Anchors", text)
        self.assertIn("你最开始是从哪里知道这件事的", text)
        self.assertIn("如果看到同学被挂，你一般会怎么做", text)
        self.assertIn("outline-guided role scoring", text)

    def test_build_project_status_report_marks_demo_only_state(self) -> None:
        from gtcoder.reporting import build_project_status_report

        run_state = {
            "current_stage": "awaiting_real_transcripts",
            "coverage": {
                "study_scope": {
                    "included_transcripts": 0,
                    "excluded_transcripts": 2,
                    "included_open": 0,
                    "excluded_open": 2,
                    "missing_artifacts": 1,
                },
                "demo_scope": {
                    "transcripts": 2,
                    "open": 2,
                    "axial_rounds": 5,
                    "selective_rounds": 2,
                },
                "axial": {
                    "total_rounds": 5,
                    "human_confirmed_rounds": 2,
                    "diff_complete_rounds": 2,
                },
                "selective": {
                    "total_rounds": 5,
                    "human_confirmed_rounds": 1,
                    "diff_complete_rounds": 1,
                },
            },
            "artifacts": {
                "excluded_transcript_ids": ["interview_001", "audio_test_001"],
                "missing_artifact_ids": ["study_transcript_001"],
            },
            "stale_dependencies": {"selective_round_ids": ["round1"]},
        }

        report = build_project_status_report(run_state)

        self.assertIn("真实研究访谈文本：0", report)
        self.assertIn("演示 / benchmark 访谈文本：2", report)
        self.assertIn("研究就绪完成度：20%", report)
        self.assertIn("study_transcript_001", report)
        self.assertIn("round1", report)

    def test_project_doctor_flags_missing_confirmed_artifacts_and_stale_wiki(self) -> None:
        from gtcoder.doctor import run_project_doctor

        interview_dir = self.paths.interview_dir("interview_001")
        interview_dir.mkdir(parents=True, exist_ok=True)
        auto_path = interview_dir / "interview_001_dialogue_auto.txt"
        auto_path.write_text("访谈者：...\n被访谈者：...\n", encoding="utf-8")

        self.store.save_transcripts(
            [
                {
                    "interview_id": "interview_001",
                    "raw_input_type": "text",
                    "raw_file_path": str(interview_dir / "raw.txt"),
                    "dialogue_auto_path": str(auto_path),
                    "dialogue_human_path": str(interview_dir / "interview_001_dialogue_human.txt"),
                    "transcript_human_confirmed": True,
                    "asr_transcript_path": "",
                    "asr_segments_path": "",
                    "asr_language": "",
                }
            ]
        )
        self.paths.wiki_index_path().write_text("# Knowledge Wiki\n", encoding="utf-8")

        findings = run_project_doctor(self.paths, self.store)
        messages = json.dumps(findings, ensure_ascii=False)

        self.assertIn("confirmed transcript", messages)
        self.assertIn("wiki", messages)

    def test_project_doctor_flags_stale_selective_upstream(self) -> None:
        from gtcoder.doctor import run_project_doctor

        interview_dir = self.paths.interview_dir("interview_001")
        interview_dir.mkdir(parents=True, exist_ok=True)
        round1_dir = self.paths.round_dir("round1")
        round2_dir = self.paths.round_dir("round2")
        round1_dir.mkdir(parents=True, exist_ok=True)
        round2_dir.mkdir(parents=True, exist_ok=True)

        transcript_human = interview_dir / "interview_001_dialogue_human.txt"
        open_human = interview_dir / "interview_001_open_human.xlsx"
        axial1_human = round1_dir / "axial_codes_human_round1.xlsx"
        axial2_human = round2_dir / "axial_codes_human_round2.xlsx"
        selective1_auto = round1_dir / "selective_codes_auto_round1.xlsx"

        for path in (transcript_human, open_human, axial1_human, axial2_human, selective1_auto):
            path.write_text("placeholder", encoding="utf-8")

        self.store.save_transcripts(
            [
                {
                    "interview_id": "interview_001",
                    "dialogue_auto_path": str(interview_dir / "interview_001_dialogue_auto.txt"),
                    "dialogue_human_path": str(transcript_human),
                    "transcript_human_confirmed": True,
                }
            ]
        )
        self.store.save_open_codes(
            [
                {
                    "interview_id": "interview_001",
                    "open_auto_path": str(interview_dir / "interview_001_open_auto.xlsx"),
                    "open_human_path": str(open_human),
                    "open_diff_path": str(interview_dir / "open_diff_interview_001.xlsx"),
                    "open_codes_human_confirmed": True,
                }
            ]
        )
        self.store.save_axial_codes(
            [
                {
                    "round_id": "round1",
                    "axial_auto_path": str(round1_dir / "axial_codes_auto_round1.xlsx"),
                    "axial_human_path": str(axial1_human),
                    "axial_diff_path": "",
                    "axial_codes_human_confirmed": True,
                },
                {
                    "round_id": "round2",
                    "axial_auto_path": str(round2_dir / "axial_codes_auto_round2.xlsx"),
                    "axial_human_path": str(axial2_human),
                    "axial_diff_path": "",
                    "axial_codes_human_confirmed": True,
                },
            ]
        )
        self.store.save_selective_codes(
            [
                {
                    "round_id": "round1",
                    "selective_auto_path": str(selective1_auto),
                    "selective_summary_path": str(round1_dir / "selective_storyline_auto_round1.md"),
                    "selective_human_path": "",
                    "selective_diff_path": "",
                    "selective_started": True,
                    "selective_codes_human_confirmed": False,
                    "source_axial_round_id": "round1",
                    "source_axial_human_path": str(axial1_human),
                }
            ]
        )
        self.paths.wiki_index_path().write_text("# Knowledge Wiki\n", encoding="utf-8")

        findings = run_project_doctor(self.paths, self.store)
        messages = json.dumps(findings, ensure_ascii=False)

        self.assertIn("stale upstream", messages)

    def test_project_doctor_flags_selective_without_review_packet(self) -> None:
        from gtcoder.doctor import run_project_doctor

        round_dir = self.paths.round_dir("round1")
        round_dir.mkdir(parents=True, exist_ok=True)
        selective_auto = round_dir / "selective_codes_auto_round1.xlsx"
        selective_auto.write_text("placeholder", encoding="utf-8")
        self.store.save_selective_codes(
            [
                {
                    "round_id": "round1",
                    "selective_auto_path": str(selective_auto),
                    "selective_summary_path": str(round_dir / "selective_storyline_auto_round1.md"),
                    "selective_started": True,
                    "selective_codes_human_confirmed": False,
                    "source_axial_round_id": "round1",
                }
            ]
        )
        self.paths.wiki_index_path().write_text("# Knowledge Wiki\n", encoding="utf-8")

        findings = run_project_doctor(self.paths, self.store)
        messages = json.dumps(findings, ensure_ascii=False)

        self.assertIn("review template", messages)

    def test_build_run_state_marks_selective_rounds_missing_source_metadata(self) -> None:
        from gtcoder.state import build_run_state

        round_dir = self.paths.round_dir("round1")
        round_dir.mkdir(parents=True, exist_ok=True)
        self.store.save_selective_codes(
            [
                {
                    "round_id": "round1",
                    "selective_auto_path": str(round_dir / "selective_codes_auto_round1.xlsx"),
                    "selective_summary_path": str(round_dir / "selective_storyline_auto_round1.md"),
                    "selective_started": True,
                }
            ]
        )

        run_state = build_run_state(self.paths, self.store)

        self.assertEqual(run_state["stale_dependencies"]["selective_round_ids_missing_source_metadata"], ["round1"])

    def test_build_selective_review_notes_mentions_upstream_and_checklist(self) -> None:
        from gtcoder.coding import build_selective_review_notes

        notes = build_selective_review_notes(
            round_id="round2",
            source_axial_round_id="round2",
            source_axial_human_path="D:/workspace/round2/axial_codes_human_round2.xlsx",
            source_open_human_paths=["D:/workspace/interview_001/interview_001_open_human.xlsx"],
            rows=[
                {
                    "selective_code_id": "round2_SC001",
                    "storyline_label": "匿名掩护下的风险权衡与行为分流",
                    "core_category": "旁观者干预决策过程",
                    "related_axial_code_ids": "round2_AC001",
                    "storyline_summary": "从事件进入到行为分流的动态过程。",
                    "process_model_notes": "保留分流和反馈。",
                    "boundary_or_tension_notes": "保留未解决张力。",
                }
            ],
        )

        self.assertIn("round2", notes)
        self.assertIn("Source axial round", notes)
        self.assertIn("Human Review Checklist", notes)
        self.assertIn("匿名掩护下的风险权衡与行为分流", notes)

    def test_generate_selective_rows_include_axial_and_open_support_fields(self) -> None:
        from gtcoder.coding import generate_selective_rows

        rows = generate_selective_rows(
            "round2",
            [
                {
                    "axial_code_id": "round2_AC001",
                    "axial_label": "群体风向推动下的参与方式重组",
                    "related_open_code_ids": "interview_001_OC001, interview_001_OC002",
                    "related_open_code_labels": "观察群体风向以防身份暴露 | 在群体风向推动下顺势参与",
                },
                {
                    "axial_code_id": "round2_AC002",
                    "axial_label": "高风险场域中的低可见补偿性支持",
                    "related_open_code_ids": "interview_001_OC003",
                    "related_open_code_labels": "在私密场景中实施低可见支持",
                },
            ],
            [],
        )

        self.assertIn("related_axial_labels", rows[0])
        self.assertIn("supporting_open_code_ids", rows[0])
        self.assertIn("supporting_open_code_labels", rows[0])
        self.assertIn("integration_rationale", rows[0])
        self.assertIn("群体风向推动下的参与方式重组", rows[0]["related_axial_labels"])
        self.assertIn("interview_001_OC001", rows[0]["supporting_open_code_ids"])
        self.assertIn("在私密场景中实施低可见支持", rows[0]["supporting_open_code_labels"])

    def test_generate_selective_rows_are_theoretical_candidates_not_final_theory(self) -> None:
        from gtcoder.coding import generate_selective_rows

        rows = generate_selective_rows(
            "round2",
            [
                {
                    "axial_code_id": "round2_AC001",
                    "axial_label": "群体气氛",
                    "related_open_code_ids": "interview_001_OC001",
                    "related_open_code_labels": "先观察群体反应再决定是否介入",
                },
                {
                    "axial_code_id": "round2_AC002",
                    "axial_label": "匿名性感知",
                    "related_open_code_ids": "interview_001_OC002",
                    "related_open_code_labels": "在匿名平台上降低公开发声顾虑",
                },
            ],
            [],
        )

        joined = " ".join(
            str(rows[0].get(field, ""))
            for field in (
                "core_category",
                "storyline_label",
                "storyline_summary",
                "process_model_notes",
                "integration_rationale",
                "boundary_or_tension_notes",
            )
        )
        self.assertIn("候选", rows[0]["core_category"])
        self.assertIn("候选", rows[0]["storyline_label"])
        self.assertIn("暂时性整合", joined)
        self.assertIn("关系命题候选", joined)
        self.assertIn("recheck", joined)
        self.assertIn("张力", rows[0]["boundary_or_tension_notes"])
        self.assertNotIn("最终理论", joined)

    def test_golden_sample_runs_open_focused_theoretical_semantics(self) -> None:
        from copy import deepcopy

        from gtcoder.audit import build_knowledge_influence_report
        from gtcoder.coding import generate_axial_rows, generate_open_rows, generate_selective_rows

        transcript_segments = [
            {
                "speaker_role": "访谈者",
                "raw_text": "如果你看到群里有人被嘲讽，你会怎么做？",
            },
            {
                "speaker_role": "被访谈者",
                "raw_text": "我会先看大家怎么反应，如果都在起哄，我一般不敢公开说话，怕他们也来骂我。",
            },
            {
                "speaker_role": "被访谈者",
                "raw_text": "如果是匿名平台，我可能会用小号解释一下，但在班级群里就只敢私下安慰。",
            },
        ]

        open_rows = generate_open_rows("golden_001", transcript_segments, [])
        open_human_snapshot = deepcopy(open_rows)

        axial_rows = generate_axial_rows("golden_round", open_rows, [])
        axial_human_snapshot = deepcopy(axial_rows)

        selective_rows = generate_selective_rows("golden_round", axial_rows, [])

        self.assertGreaterEqual(len(open_rows), 2)
        self.assertTrue(all(row["speaker_role"] == "被访谈者" for row in open_rows))
        self.assertTrue(all(row["evidence_span"] == row["raw_text"] for row in open_rows))

        axial_labels = {row["axial_label"] for row in axial_rows}
        self.assertTrue({"群体气氛", "匿名性感知"} & axial_labels)
        self.assertFalse(any("降低旁观者介入责任感" in label for label in axial_labels))
        self.assertTrue(any("机制" in row["mechanism_summary"] for row in axial_rows))
        self.assertTrue(all(row["related_open_code_ids"] for row in axial_rows))

        selective_text = " ".join(
            str(selective_rows[0].get(field, ""))
            for field in (
                "core_category",
                "storyline_label",
                "storyline_summary",
                "process_model_notes",
                "integration_rationale",
                "boundary_or_tension_notes",
            )
        )
        self.assertIn("候选", selective_text)
        self.assertIn("暂时性整合", selective_text)
        self.assertIn("关系命题候选", selective_text)
        self.assertIn("recheck", selective_text)
        self.assertIn("张力", selective_text)
        self.assertNotIn("最终理论", selective_text)

        self.assertEqual(open_rows, open_human_snapshot)
        self.assertEqual(axial_rows, axial_human_snapshot)

        report = build_knowledge_influence_report("selective", "golden_round", None, selective_rows)
        self.assertEqual(report["stage"], "selective")
        self.assertEqual(report["artifact_id"], "golden_round")
        self.assertEqual(report["output_count"], len(selective_rows))

    def test_refresh_stale_dependency_notes_reports_stale_and_current_rounds(self) -> None:
        from gtcoder.wiki import initialize_wiki, refresh_all_wiki

        transcript_human = self.paths.interview_dir("interview_001") / "interview_001_dialogue_human.txt"
        open_human = self.paths.interview_dir("interview_001") / "interview_001_open_human.xlsx"
        round1_dir = self.paths.round_dir("round1")
        round2_dir = self.paths.round_dir("round2")
        round1_dir.mkdir(parents=True, exist_ok=True)
        round2_dir.mkdir(parents=True, exist_ok=True)
        transcript_human.parent.mkdir(parents=True, exist_ok=True)
        for path in (
            transcript_human,
            open_human,
            round1_dir / "axial_codes_human_round1.xlsx",
            round2_dir / "axial_codes_human_round2.xlsx",
            round1_dir / "selective_codes_auto_round1.xlsx",
            round2_dir / "selective_codes_auto_round2.xlsx",
        ):
            path.write_text("placeholder", encoding="utf-8")

        self.store.save_transcripts(
            [
                {
                    "interview_id": "interview_001",
                    "dialogue_auto_path": str(transcript_human.parent / "interview_001_dialogue_auto.txt"),
                    "dialogue_human_path": str(transcript_human),
                    "transcript_human_confirmed": True,
                }
            ]
        )
        self.store.save_open_codes(
            [
                {
                    "interview_id": "interview_001",
                    "open_auto_path": str(transcript_human.parent / "interview_001_open_auto.xlsx"),
                    "open_human_path": str(open_human),
                    "open_diff_path": str(transcript_human.parent / "open_diff_interview_001.xlsx"),
                    "open_codes_human_confirmed": True,
                }
            ]
        )
        self.store.save_axial_codes(
            [
                {
                    "round_id": "round1",
                    "axial_auto_path": str(round1_dir / "axial_codes_auto_round1.xlsx"),
                    "axial_human_path": str(round1_dir / "axial_codes_human_round1.xlsx"),
                    "axial_diff_path": "",
                    "axial_codes_human_confirmed": True,
                },
                {
                    "round_id": "round2",
                    "axial_auto_path": str(round2_dir / "axial_codes_auto_round2.xlsx"),
                    "axial_human_path": str(round2_dir / "axial_codes_human_round2.xlsx"),
                    "axial_diff_path": "",
                    "axial_codes_human_confirmed": True,
                },
            ]
        )
        self.store.save_selective_codes(
            [
                {
                    "round_id": "round1",
                    "selective_auto_path": str(round1_dir / "selective_codes_auto_round1.xlsx"),
                    "selective_summary_path": str(round1_dir / "selective_storyline_auto_round1.md"),
                    "selective_started": True,
                    "source_axial_round_id": "round1",
                    "source_axial_human_path": str(round1_dir / "axial_codes_human_round1.xlsx"),
                },
                {
                    "round_id": "round2",
                    "selective_auto_path": str(round2_dir / "selective_codes_auto_round2.xlsx"),
                    "selective_summary_path": str(round2_dir / "selective_storyline_auto_round2.md"),
                    "selective_started": True,
                    "source_axial_round_id": "round2",
                    "source_axial_human_path": str(round2_dir / "axial_codes_human_round2.xlsx"),
                },
            ]
        )

        initialize_wiki(self.paths)
        refresh_all_wiki(self.paths, self.store)
        text = self.paths.stale_dependency_notes_path().read_text(encoding="utf-8")

        self.assertIn("round1", text)
        self.assertIn("stale", text)
        self.assertIn("round2", text)

    def test_copy_into_workspace_is_noop_for_same_file(self) -> None:
        same_file = self.paths.workspace_dir / "same.txt"
        same_file.write_text("hello", encoding="utf-8")

        copied = copy_into_workspace(same_file, same_file)

        self.assertEqual(copied, same_file)
        self.assertEqual(same_file.read_text(encoding="utf-8"), "hello")

    def test_build_few_shot_package_ranks_similar_examples(self) -> None:
        from gtcoder.style import StageStyleContext, StyleExample, build_few_shot_package

        context = StageStyleContext(
            stage="open",
            rules=["保留情境条件", "保留行动张力"],
            examples=[
                StyleExample(
                    source_text="我在匿名群里更犹豫要不要帮忙",
                    preferred_label="在匿名群聊里因风险感上升而犹豫是否介入",
                    note="changed",
                    origin="open_diff_a.json",
                ),
                StyleExample(
                    source_text="我会先看其他人怎么反应再决定",
                    preferred_label="先观察他人反应再决定自己怎么做",
                    note="changed",
                    origin="open_diff_b.json",
                ),
            ],
            signals={"preserve_context", "preserve_tension"},
        )

        package = build_few_shot_package("匿名群里让我更犹豫要不要帮忙", context, max_examples=2)

        self.assertEqual(package.stage, "open")
        self.assertEqual(len(package.examples), 2)
        self.assertGreaterEqual(package.examples[0].score, package.examples[1].score)
        self.assertEqual(package.examples[0].example.preferred_label, "在匿名群聊里因风险感上升而犹豫是否介入")

    def test_generate_axial_rows_can_absorb_similar_human_case(self) -> None:
        from gtcoder.coding import generate_axial_rows
        from gtcoder.style import StageStyleContext, StyleExample

        open_rows = [
            {
                "open_code_id": "demo_OC001",
                "open_code_label": "先观察他人反应再决定自己怎么做",
                "raw_text": "我通常会先看看别人怎么反应再决定自己做什么。",
            },
            {
                "open_code_id": "demo_OC002",
                "open_code_label": "在群体压力下跟着附和或起哄",
                "raw_text": "有时候大家都在起哄，我也会跟着说两句。",
            },
        ]
        style_context = StageStyleContext(
            stage="axial",
            rules=["机制优先", "边界清楚"],
            examples=[
                StyleExample(
                    source_text="群体气氛如何推着旁观者做决定 先观察他人反应再决定自己怎么做 在群体压力下跟着附和或起哄",
                    preferred_label="群体气氛把旁观者推向观察、附和或延后介入的分流机制",
                    note="这些开放编码都指向同一个共同机制：旁观者会先读取群体气氛，再调整自己的介入路径。",
                    origin="axial_diff_round_human.json",
                )
            ],
            signals={"mechanism_first", "boundary_first"},
        )

        rows = generate_axial_rows("roundX", open_rows, [], style_context=style_context)

        self.assertEqual(rows[0]["axial_label"], "群体气氛")
        self.assertIn("axial_diff_round_human.json", rows[0]["definition"])
        self.assertIn("few-shot", rows[0]["mechanism_summary"])
        self.assertIn("旁观者会先读取群体气氛", rows[0]["mechanism_summary"])

    def test_generate_axial_rows_keeps_mechanism_sentence_out_of_label(self) -> None:
        from gtcoder.coding import generate_axial_rows
        from gtcoder.style import StageStyleContext, StyleExample

        open_rows = [
            {
                "open_code_id": "demo_OC001",
                "open_code_label": "在匿名平台上降低公开发声顾虑",
                "raw_text": "那个地方可以匿名，所以我会更敢说一点。",
            },
            {
                "open_code_id": "demo_OC002",
                "open_code_label": "担心实名场景中被同学认出来",
                "raw_text": "如果是在班级群，我就怕他们知道是我。",
            },
        ]
        style_context = StageStyleContext(
            stage="axial",
            rules=["机制优先", "边界清楚"],
            examples=[
                StyleExample(
                    source_text="匿名平台 实名场景 发声顾虑",
                    preferred_label="匿名性降低旁观者介入责任感",
                    note="机制应写入说明字段，而不是作为范畴名称。",
                    origin="axial_diff_round_human.json",
                )
            ],
            signals={"mechanism_first"},
        )

        rows = generate_axial_rows("roundX", open_rows, [], style_context=style_context)

        self.assertEqual(rows[0]["axial_label"], "匿名性感知")
        self.assertNotEqual(rows[0]["axial_label"], "匿名性降低旁观者介入责任感")
        self.assertIn("匿名性降低旁观者介入责任感", rows[0]["mechanism_summary"])

    def test_refresh_few_shot_cases_writes_curated_wiki_page(self) -> None:
        from gtcoder.wiki import initialize_wiki, refresh_all_wiki

        interview_dir = self.paths.interview_dir("interview_001")
        interview_dir.mkdir(parents=True, exist_ok=True)
        save_json(
            interview_dir / "open_diff_interview_001.json",
            [
                {
                    "segment_id": "interview_001_SEG001",
                    "raw_text": "我在匿名群里更犹豫要不要帮忙。",
                    "auto_open_code": "感到犹豫",
                    "human_open_code": "在匿名群聊里因风险感上升而犹豫是否介入",
                    "changed_flag": True,
                    "change_note": "",
                }
            ],
        )
        round_dir = self.paths.round_dir("roundA")
        round_dir.mkdir(parents=True, exist_ok=True)
        save_json(
            round_dir / "axial_diff_roundA.json",
            [
                {
                    "axial_code_id": "roundA_AC001",
                    "auto_axial_label": "影响因素",
                    "human_axial_label": "群体气氛把旁观者推向观察、附和或延后介入的分流机制",
                    "auto_definition": "笼统因素汇总",
                    "human_definition": "旁观者会先读取群体气氛，再调整自己的介入路径。",
                    "changed_flag": True,
                    "change_note": "",
                }
            ],
        )
        self.store.save_open_codes(
            [
                {
                    "interview_id": "interview_001",
                    "open_auto_path": str(interview_dir / "interview_001_open_auto.xlsx"),
                    "open_human_path": str(interview_dir / "interview_001_open_human.xlsx"),
                    "open_diff_path": str(interview_dir / "open_diff_interview_001.xlsx"),
                    "open_codes_human_confirmed": True,
                }
            ]
        )
        self.store.save_axial_codes(
            [
                {
                    "round_id": "roundA",
                    "axial_auto_path": str(round_dir / "axial_codes_auto_roundA.xlsx"),
                    "axial_human_path": str(round_dir / "axial_codes_human_roundA.xlsx"),
                    "axial_diff_path": str(round_dir / "axial_diff_roundA.xlsx"),
                    "axial_codes_human_confirmed": True,
                }
            ]
        )

        initialize_wiki(self.paths)
        refresh_all_wiki(self.paths, self.store)

        page = self.paths.wiki_dir / "few_shot_cases.md"
        self.assertTrue(page.exists())
        text = page.read_text(encoding="utf-8")
        self.assertIn("Open Coding Cases", text)
        self.assertIn("Axial Coding Cases", text)
        self.assertIn("在匿名群聊里因风险感上升而犹豫是否介入", text)
        self.assertIn("群体气氛把旁观者推向观察、附和或延后介入的分流机制", text)

    def test_style_context_prefers_curated_few_shot_cases(self) -> None:
        from gtcoder.style import build_stage_style_context

        self.paths.open_style_rules_path().write_text(
            "# Open Coding Style Rules\n\n## New Rules This Round\n\n- 保留情境条件。\n",
            encoding="utf-8",
        )
        (self.paths.wiki_dir / "few_shot_cases.md").write_text(
            "# Few-Shot Cases\n\n"
            "## Open Coding Cases\n\n"
            "### 1. interview_001_SEG001\n\n"
            "- Raw: 我在匿名群里更犹豫要不要帮忙。\n"
            "- Preferred label: 在匿名群聊里因风险感上升而犹豫是否介入\n"
            "- Note: curated\n"
            "- Source: open_diff_interview_001.json\n",
            encoding="utf-8",
        )

        context = build_stage_style_context("open", self.paths, self.store)

        self.assertTrue(context.examples)
        self.assertEqual(context.examples[0].preferred_label, "在匿名群聊里因风险感上升而犹豫是否介入")
        self.assertIn("few_shot_cases.md", context.examples[0].origin)


    def test_generate_open_diff_rows_includes_change_type(self) -> None:
        from gtcoder.coding import generate_open_diff_rows

        auto_rows = [
            {
                "segment_id": "interview_001_SEG001",
                "raw_text": "其实我想帮她，但又怕他们转头来骂我。",
                "open_code_label": "帮助意愿",
            }
        ]
        human_rows = [
            {
                "segment_id": "interview_001_SEG001",
                "open_code_label": "想帮但因担心被围攻而退缩",
            }
        ]

        diff_rows = generate_open_diff_rows(auto_rows, human_rows)

        self.assertEqual(diff_rows[0]["change_type"], "lost_tension_restored")

    def test_refresh_open_style_rules_summarizes_change_types(self) -> None:
        from gtcoder.wiki import initialize_wiki, refresh_open_style_rules

        interview_dir = self.paths.interview_dir("interview_001")
        interview_dir.mkdir(parents=True, exist_ok=True)
        save_json(
            interview_dir / "open_diff_interview_001.json",
            [
                {
                    "segment_id": "interview_001_SEG001",
                    "raw_text": "大家都点赞，我也就顺手点了一个。",
                    "auto_open_code": "群体影响",
                    "human_open_code": "在群体风向推动下顺势参与",
                    "changed_flag": True,
                    "change_note": "",
                    "change_type": "topic_to_process",
                },
                {
                    "segment_id": "interview_001_SEG002",
                    "raw_text": "其实我想帮她，但又怕他们转头来骂我。",
                    "auto_open_code": "帮助意愿",
                    "human_open_code": "想帮但因担心被围攻而退缩",
                    "changed_flag": True,
                    "change_note": "",
                    "change_type": "lost_tension_restored",
                },
            ],
        )
        self.store.save_open_codes(
            [
                {
                    "interview_id": "interview_001",
                    "open_auto_path": str(interview_dir / "interview_001_open_auto.xlsx"),
                    "open_human_path": str(interview_dir / "interview_001_open_human.xlsx"),
                    "open_diff_path": str(interview_dir / "open_diff_interview_001.xlsx"),
                    "open_codes_human_confirmed": True,
                }
            ]
        )

        initialize_wiki(self.paths)
        refresh_open_style_rules(self.paths, self.store)
        text = self.paths.open_style_rules_path().read_text(encoding="utf-8")

        self.assertIn("topic_to_process", text)
        self.assertIn("lost_tension_restored", text)

    def test_generate_axial_diff_rows_includes_change_type(self) -> None:
        from gtcoder.coding import generate_axial_diff_rows

        auto_rows = [
            {
                "axial_code_id": "round1_AC001",
                "axial_label": "\u5e73\u53f0\u56e0\u7d20",
                "definition": "\u628a\u5e73\u53f0\u76f8\u5173\u5185\u5bb9\u653e\u5728\u4e00\u8d77\u3002",
            }
        ]
        human_rows = [
            {
                "axial_code_id": "round1_AC001",
                "axial_label": "\u4e0d\u540c\u53ef\u89c1\u6027\u573a\u57df\u4e2d\u7684\u8868\u8fbe\u5c3a\u5ea6\u53d8\u5316",
                "definition": "\u4eba\u5de5\u628a\u5e73\u53f0\u540d\u79f0\u9000\u56de\u5230\u53ef\u89c1\u6027\u548c\u8868\u8fbe\u98ce\u9669\u8c03\u8282\u8fd9\u4e2a\u5171\u540c\u673a\u5236\u3002",
            }
        ]

        diff_rows = generate_axial_diff_rows(auto_rows, human_rows)

        self.assertEqual(diff_rows[0]["change_type"], "topic_bucket_to_mechanism")

    def test_refresh_axial_style_rules_summarizes_change_types(self) -> None:
        from gtcoder.wiki import initialize_wiki, refresh_axial_style_rules

        round_dir = self.paths.round_dir("roundA")
        round_dir.mkdir(parents=True, exist_ok=True)
        save_json(
            round_dir / "axial_diff_roundA.json",
            [
                {
                    "axial_code_id": "roundA_AC001",
                    "auto_axial_label": "\u5e73\u53f0\u5dee\u5f02",
                    "human_axial_label": "\u4e0d\u540c\u53ef\u89c1\u6027\u573a\u57df\u4e2d\u7684\u8868\u8fbe\u5c3a\u5ea6\u53d8\u5316",
                    "auto_definition": "\u628a\u5e73\u53f0\u76f8\u5173\u5185\u5bb9\u653e\u5728\u4e00\u8d77\u3002",
                    "human_definition": "\u4ece\u53ef\u89c1\u6027\u3001\u533f\u540d\u673a\u5236\u548c\u66dd\u9732\u98ce\u9669\u7684\u5171\u540c\u673a\u5236\u6765\u91cd\u5199\u8fd9\u4e2a\u8303\u7574\u3002",
                    "changed_flag": True,
                    "change_note": "",
                    "change_type": "topic_bucket_to_mechanism",
                },
                {
                    "axial_code_id": "roundA_AC002",
                    "auto_axial_label": "\u9690\u853d\u652f\u6301",
                    "human_axial_label": "\u9690\u853d\u652f\u6301",
                    "auto_definition": "\u6307\u79c1\u4e0b\u5b89\u6170\u3002",
                    "human_definition": "\u9650\u5b9a\u5728\u9ad8\u98ce\u9669\u573a\u57df\u4e2d\u7684\u4f4e\u53ef\u89c1\u8865\u507f\u6027\u652f\u6301\uff0c\u4e0d\u5305\u542b\u516c\u5f00\u4ecb\u5165\u3002",
                    "changed_flag": True,
                    "change_note": "",
                    "change_type": "boundary_clarified",
                },
                {
                    "axial_code_id": "roundA_AC003",
                    "auto_axial_label": "\u65c1\u89c2\u8005\u51b7\u6f20",
                    "human_axial_label": "\u57fa\u4e8e\u5e72\u9884\u4ee3\u4ef7\u8bc4\u4f30\u7684\u7b56\u7565\u6027\u6c89\u9ed8",
                    "auto_definition": "\u6307\u4e0d\u4ecb\u5165\u4e8b\u4ef6\u3002",
                    "human_definition": "\u4fdd\u7559\u516c\u5f00\u9000\u7f29\u4e0e\u79c1\u4e0b\u8865\u507f\u4e4b\u95f4\u7684\u5185\u90e8\u5dee\u5f02\u3002",
                    "changed_flag": True,
                    "change_note": "",
                    "change_type": "internal_variation_restored",
                },
            ],
        )
        self.store.save_axial_codes(
            [
                {
                    "round_id": "roundA",
                    "axial_auto_path": str(round_dir / "axial_codes_auto_roundA.xlsx"),
                    "axial_human_path": str(round_dir / "axial_codes_human_roundA.xlsx"),
                    "axial_diff_path": str(round_dir / "axial_diff_roundA.xlsx"),
                    "axial_codes_human_confirmed": True,
                }
            ]
        )

        initialize_wiki(self.paths)
        refresh_axial_style_rules(self.paths, self.store)
        text = self.paths.axial_style_rules_path().read_text(encoding="utf-8")

        self.assertIn("topic_bucket_to_mechanism", text)
        self.assertIn("boundary_clarified", text)
        self.assertIn("internal_variation_restored", text)

    def test_build_stage_style_context_axial_reads_acs_v2_rules(self) -> None:
        from gtcoder.style import build_stage_style_context

        self.paths.axial_style_rules_path().write_text(
            "# Axial Coding Style Rules\n\n"
            "## New Rules This Round\n\n"
            "- \u4f18\u5148\u89e3\u91ca\u5171\u540c\u673a\u5236\u3002\n",
            encoding="utf-8",
        )
        (self.paths.wiki_dir / "axial_coding_standard_v2.md").write_text(
            "# \u8f74\u5fc3\u7f16\u7801\u6807\u51c6\uff08Axial Coding Standard, ACS\uff09v2\n\n"
            "## \u5341\u56db\u3001\u7ed9 Codex \u7684\u4e00\u53e5\u6267\u884c\u8bf4\u660e\n\n"
            "- \u8f74\u5fc3\u7f16\u7801\u5e94\u4f18\u5148\u4f53\u73b0\u5171\u540c\u673a\u5236\u800c\u4e0d\u662f\u4e3b\u9898\u6876\u3002\n"
            "- \u8981\u4fdd\u7559\u8fb9\u754c\u3001\u6761\u4ef6\u5dee\u5f02\u548c\u884c\u4e3a\u5206\u6d41\u903b\u8f91\u3002\n",
            encoding="utf-8",
        )

        context = build_stage_style_context("axial", self.paths, self.store)

        self.assertIn("\u8f74\u5fc3\u7f16\u7801\u5e94\u4f18\u5148\u4f53\u73b0\u5171\u540c\u673a\u5236\u800c\u4e0d\u662f\u4e3b\u9898\u6876\u3002", context.rules)
        self.assertIn("mechanism_first", context.signals)
        self.assertIn("boundary_first", context.signals)

    def test_generate_selective_diff_rows_includes_change_type(self) -> None:
        from gtcoder.coding import generate_selective_diff_rows

        auto_rows = [
            {
                "selective_code_id": "round1_SC001",
                "core_category": "\u533f\u540d\u73af\u5883\u4e0b\u7684\u884c\u4e3a\u9009\u62e9",
                "storyline_label": "\u533f\u540d\u73af\u5883\u4e0b\u7684\u884c\u4e3a\u9009\u62e9",
                "storyline_summary": "\u603b\u7ed3\u4e86\u533f\u540d\u4e0e\u884c\u4e3a\u4e4b\u95f4\u7684\u5173\u7cfb\u3002",
                "boundary_or_tension_notes": "",
            }
        ]
        human_rows = [
            {
                "selective_code_id": "round1_SC001",
                "core_category": "\u533f\u540d\u63a9\u62a4\u4e0b\u7684\u98ce\u9669\u6743\u8861\u4e0e\u884c\u4e3a\u5206\u6d41",
                "storyline_label": "\u533f\u540d\u63a9\u62a4\u4e0b\u7684\u98ce\u9669\u6743\u8861\u4e0e\u884c\u4e3a\u5206\u6d41",
                "storyline_summary": "\u4ece\u4e8b\u4ef6\u8fdb\u5165\u3001\u98ce\u9669\u5224\u65ad\u5230\u884c\u4e3a\u5206\u6d41\u7684\u52a8\u6001\u8fc7\u7a0b\u3002",
                "boundary_or_tension_notes": "\u533f\u540d\u63a9\u62a4\u901a\u5e38\u964d\u4f4e\u8d23\u4efb\u611f\uff0c\u4f46\u4e5f\u53ef\u80fd\u652f\u6301\u4f4e\u98ce\u9669\u5e2e\u52a9\u3002",
            }
        ]

        diff_rows = generate_selective_diff_rows(auto_rows, human_rows)

        self.assertEqual(diff_rows[0]["change_type"], "summary_to_storyline")

    def test_refresh_selective_style_rules_summarizes_change_types(self) -> None:
        from gtcoder.wiki import initialize_wiki, refresh_selective_style_rules

        round_dir = self.paths.round_dir("roundS")
        round_dir.mkdir(parents=True, exist_ok=True)
        save_json(
            round_dir / "selective_diff_roundS.json",
            [
                {
                    "selective_code_id": "roundS_SC001",
                    "auto_storyline_label": "\u533f\u540d\u73af\u5883\u4e0b\u7684\u884c\u4e3a\u9009\u62e9",
                    "human_storyline_label": "\u533f\u540d\u63a9\u62a4\u4e0b\u7684\u98ce\u9669\u6743\u8861\u4e0e\u884c\u4e3a\u5206\u6d41",
                    "auto_storyline_summary": "\u603b\u7ed3\u4e86\u533f\u540d\u4e0e\u884c\u4e3a\u4e4b\u95f4\u7684\u5173\u7cfb\u3002",
                    "human_storyline_summary": "\u4ece\u4e8b\u4ef6\u8fdb\u5165\u3001\u98ce\u9669\u5224\u65ad\u5230\u884c\u4e3a\u5206\u6d41\u7684\u52a8\u6001\u8fc7\u7a0b\u3002",
                    "changed_flag": True,
                    "change_note": "",
                    "change_type": "summary_to_storyline",
                },
                {
                    "selective_code_id": "roundS_SC002",
                    "auto_storyline_label": "\u5e73\u53f0\u5f71\u54cd\u51b3\u7b56",
                    "human_storyline_label": "\u4e0d\u540c\u53ef\u89c1\u6027\u573a\u57df\u4e2d\u7684\u652f\u6301\u8def\u5f84\u5206\u5316",
                    "auto_storyline_summary": "\u5e73\u53f0\u5f71\u54cd\u4e86\u51b3\u7b56\u3002",
                    "human_storyline_summary": "\u4ece\u9ad8\u53ef\u89c1\u573a\u57df\u7684\u516c\u5f00\u9000\u7f29\u5230\u79c1\u4e0b\u8865\u507f\u6027\u652f\u6301\u7684\u5206\u5316\u8fc7\u7a0b\u3002",
                    "changed_flag": True,
                    "change_note": "",
                    "change_type": "dynamic_process_restored",
                },
                {
                    "selective_code_id": "roundS_SC003",
                    "auto_storyline_label": "\u9ad8\u53ef\u89c1\u5e73\u53f0\u603b\u662f\u538b\u5236\u53d1\u58f0",
                    "human_storyline_label": "\u9ad8\u53ef\u89c1\u573a\u57df\u591a\u6570\u65f6\u538b\u4f4e\u516c\u5f00\u53d1\u58f0\uff0c\u4f46\u4f1a\u6fc0\u53d1\u79c1\u4e0b\u8865\u507f",
                    "auto_storyline_summary": "\u9ad8\u53ef\u89c1\u5e73\u53f0\u603b\u662f\u538b\u5236\u53d1\u58f0\u3002",
                    "human_storyline_summary": "\u4fdd\u7559\u4e86\u9ad8\u98ce\u9669\u573a\u57df\u4e2d\u7684\u5f20\u529b\u548c\u53cd\u4f8b\u3002",
                    "changed_flag": True,
                    "change_note": "",
                    "change_type": "tension_reintroduced",
                },
            ],
        )
        self.store.save_selective_codes(
            [
                {
                    "round_id": "roundS",
                    "selective_auto_path": str(round_dir / "selective_codes_auto_roundS.xlsx"),
                    "selective_summary_path": str(round_dir / "selective_storyline_auto_roundS.md"),
                    "selective_human_path": str(round_dir / "selective_codes_human_roundS.xlsx"),
                    "selective_diff_path": str(round_dir / "selective_diff_roundS.xlsx"),
                    "selective_started": True,
                    "selective_codes_human_confirmed": True,
                }
            ]
        )

        initialize_wiki(self.paths)
        refresh_selective_style_rules(self.paths, self.store)
        text = self.paths.selective_style_rules_path().read_text(encoding="utf-8")

        self.assertIn("summary_to_storyline", text)
        self.assertIn("dynamic_process_restored", text)
        self.assertIn("tension_reintroduced", text)

    def test_build_stage_style_context_selective_reads_scs_v2_rules(self) -> None:
        from gtcoder.style import build_stage_style_context

        self.paths.selective_style_rules_path().write_text(
            "# Selective Coding Style Rules\n\n"
            "## New Rules This Round\n\n"
            "- \u5141\u8bb8\u6682\u65f6\u6027\u6574\u5408\u3002\n",
            encoding="utf-8",
        )
        (self.paths.wiki_dir / "selective_coding_standard_v2.md").write_text(
            "# \u9009\u62e9\u6027\u7f16\u7801\u6807\u51c6\uff08Selective Coding Standard, SCS\uff09v2\n\n"
            "## \u5341\u56db\u3001\u7ed9 Codex \u7684\u4e00\u53e5\u6267\u884c\u8bf4\u660e\n\n"
            "- \u8f93\u51fa\u5e94\u4f18\u5148\u5f62\u6210\u6709\u8fc7\u7a0b\u611f\u3001\u4fdd\u7559\u7814\u7a76\u60c5\u5883\u3001\u80fd\u6574\u5408\u5173\u952e\u8f74\u5fc3\u8303\u7574\u7684\u4e3b\u7ebf\u5019\u9009\u3002\n"
            "- \u907f\u514d\u9000\u5316\u4e3a\u5168\u6587\u603b\u7ed3\u3001\u7a7a\u6cdb\u53e3\u53f7\u6216\u8fc7\u65e9\u5b9a\u7a3f\u3002\n"
            "- \u4fdd\u7559\u5f20\u529b\u5907\u6ce8\u548c\u6682\u65f6\u6027\u6574\u5408\u3002\n",
            encoding="utf-8",
        )

        context = build_stage_style_context("selective", self.paths, self.store)

        self.assertIn("\u8f93\u51fa\u5e94\u4f18\u5148\u5f62\u6210\u6709\u8fc7\u7a0b\u611f\u3001\u4fdd\u7559\u7814\u7a76\u60c5\u5883\u3001\u80fd\u6574\u5408\u5173\u952e\u8f74\u5fc3\u8303\u7574\u7684\u4e3b\u7ebf\u5019\u9009\u3002", context.rules)
        self.assertIn("candidate_not_conclusion", context.signals)
        self.assertIn("keep_unresolved_tension", context.signals)

    def test_refresh_few_shot_cases_writes_selective_curated_cases(self) -> None:
        from gtcoder.wiki import initialize_wiki, refresh_all_wiki

        round_dir = self.paths.round_dir("roundS")
        round_dir.mkdir(parents=True, exist_ok=True)
        save_json(
            round_dir / "selective_diff_roundS.json",
            [
                {
                    "selective_code_id": "roundS_SC001",
                    "auto_storyline_label": "\u533f\u540d\u73af\u5883\u4e0b\u7684\u884c\u4e3a\u9009\u62e9",
                    "human_storyline_label": "\u533f\u540d\u63a9\u62a4\u4e0b\u7684\u98ce\u9669\u6743\u8861\u4e0e\u884c\u4e3a\u5206\u6d41",
                    "auto_storyline_summary": "\u603b\u7ed3\u4e86\u533f\u540d\u4e0e\u884c\u4e3a\u4e4b\u95f4\u7684\u5173\u7cfb\u3002",
                    "human_storyline_summary": "\u4ece\u4e8b\u4ef6\u8fdb\u5165\u3001\u98ce\u9669\u5224\u65ad\u5230\u884c\u4e3a\u5206\u6d41\u7684\u52a8\u6001\u8fc7\u7a0b\u3002",
                    "changed_flag": True,
                    "change_note": "",
                    "change_type": "summary_to_storyline",
                }
            ],
        )
        self.store.save_selective_codes(
            [
                {
                    "round_id": "roundS",
                    "selective_auto_path": str(round_dir / "selective_codes_auto_roundS.xlsx"),
                    "selective_summary_path": str(round_dir / "selective_storyline_auto_roundS.md"),
                    "selective_human_path": str(round_dir / "selective_codes_human_roundS.xlsx"),
                    "selective_diff_path": str(round_dir / "selective_diff_roundS.xlsx"),
                    "selective_started": True,
                    "selective_codes_human_confirmed": True,
                }
            ]
        )

        initialize_wiki(self.paths)
        refresh_all_wiki(self.paths, self.store)

        page = self.paths.wiki_dir / "few_shot_cases.md"
        text = page.read_text(encoding="utf-8")
        self.assertIn("Selective Coding Cases", text)
        self.assertIn("summary_to_storyline", text)
        self.assertIn("\u533f\u540d\u63a9\u62a4\u4e0b\u7684\u98ce\u9669\u6743\u8861\u4e0e\u884c\u4e3a\u5206\u6d41", text)

    def test_refresh_few_shot_cases_keeps_aligned_selective_anchor(self) -> None:
        from gtcoder.wiki import initialize_wiki, refresh_all_wiki

        round_dir = self.paths.round_dir("roundS")
        round_dir.mkdir(parents=True, exist_ok=True)
        save_json(
            round_dir / "selective_diff_roundS.json",
            [
                {
                    "selective_code_id": "roundS_SC001",
                    "auto_storyline_label": "\u533f\u540d\u63a9\u62a4\u4e0b\u7684\u98ce\u9669\u6743\u8861\u4e0e\u884c\u4e3a\u5206\u6d41",
                    "human_storyline_label": "\u533f\u540d\u63a9\u62a4\u4e0b\u7684\u98ce\u9669\u6743\u8861\u4e0e\u884c\u4e3a\u5206\u6d41",
                    "auto_storyline_summary": "\u4ece\u4e8b\u4ef6\u8fdb\u5165\u5230\u884c\u4e3a\u5206\u6d41\u7684\u52a8\u6001\u8fc7\u7a0b\u3002",
                    "human_storyline_summary": "\u4ece\u4e8b\u4ef6\u8fdb\u5165\u5230\u884c\u4e3a\u5206\u6d41\u7684\u52a8\u6001\u8fc7\u7a0b\u3002",
                    "changed_flag": False,
                    "change_note": "",
                    "change_type": "unchanged",
                }
            ],
        )
        self.store.save_selective_codes(
            [
                {
                    "round_id": "roundS",
                    "selective_auto_path": str(round_dir / "selective_codes_auto_roundS.xlsx"),
                    "selective_summary_path": str(round_dir / "selective_storyline_auto_roundS.md"),
                    "selective_human_path": str(round_dir / "selective_codes_human_roundS.xlsx"),
                    "selective_diff_path": str(round_dir / "selective_diff_roundS.xlsx"),
                    "selective_started": True,
                    "selective_codes_human_confirmed": True,
                    "selective_trust_status": "human_confirmed",
                }
            ]
        )

        initialize_wiki(self.paths)
        refresh_all_wiki(self.paths, self.store)
        text = self.paths.few_shot_cases_path().read_text(encoding="utf-8")

        self.assertIn("demo-only selective anchor", text)
        self.assertIn("\u533f\u540d\u63a9\u62a4\u4e0b\u7684\u98ce\u9669\u6743\u8861\u4e0e\u884c\u4e3a\u5206\u6d41", text)

    def test_refresh_selective_style_rules_only_lists_current_demo_anchor_rounds(self) -> None:
        from gtcoder.wiki import initialize_wiki, refresh_selective_style_rules

        round1_dir = self.paths.round_dir("round1")
        round2_dir = self.paths.round_dir("round2")
        round1_dir.mkdir(parents=True, exist_ok=True)
        round2_dir.mkdir(parents=True, exist_ok=True)
        save_json(
            round1_dir / "selective_diff_round1.json",
            [
                {
                    "selective_code_id": "round1_SC001",
                    "auto_storyline_label": "old",
                    "human_storyline_label": "old",
                    "auto_storyline_summary": "old",
                    "human_storyline_summary": "old",
                    "changed_flag": False,
                    "change_note": "",
                    "change_type": "unchanged",
                }
            ],
        )
        save_json(
            round2_dir / "selective_diff_round2.json",
            [
                {
                    "selective_code_id": "round2_SC001",
                    "auto_storyline_label": "new",
                    "human_storyline_label": "new",
                    "auto_storyline_summary": "new",
                    "human_storyline_summary": "new",
                    "changed_flag": False,
                    "change_note": "",
                    "change_type": "unchanged",
                }
            ],
        )
        self.store.save_selective_codes(
            [
                {
                    "round_id": "round1",
                    "selective_auto_path": str(round1_dir / "selective_codes_auto_round1.xlsx"),
                    "selective_summary_path": str(round1_dir / "selective_storyline_auto_round1.md"),
                    "selective_human_path": str(round1_dir / "selective_codes_human_round1.xlsx"),
                    "selective_diff_path": str(round1_dir / "selective_diff_round1.xlsx"),
                    "selective_started": True,
                    "selective_codes_human_confirmed": False,
                    "selective_trust_status": "archived_demo",
                },
                {
                    "round_id": "round2",
                    "selective_auto_path": str(round2_dir / "selective_codes_auto_round2.xlsx"),
                    "selective_summary_path": str(round2_dir / "selective_storyline_auto_round2.md"),
                    "selective_human_path": str(round2_dir / "selective_codes_human_round2.xlsx"),
                    "selective_diff_path": str(round2_dir / "selective_diff_round2.xlsx"),
                    "selective_started": True,
                    "selective_codes_human_confirmed": True,
                    "selective_trust_status": "human_confirmed",
                },
            ]
        )

        initialize_wiki(self.paths)
        refresh_selective_style_rules(self.paths, self.store)
        text = self.paths.selective_style_rules_path().read_text(encoding="utf-8")

        self.assertIn("round2", text)
        self.assertIn("demo-only current anchor", text)
        self.assertNotIn("round1:", text)

    def test_refresh_storyline_candidates_skips_archived_demo_rounds(self) -> None:
        from gtcoder.wiki import initialize_wiki, refresh_storyline_candidates

        round1_dir = self.paths.round_dir("round1")
        round2_dir = self.paths.round_dir("round2")
        round1_dir.mkdir(parents=True, exist_ok=True)
        round2_dir.mkdir(parents=True, exist_ok=True)
        save_json(
            round1_dir / "selective_codes_auto_round1.json",
            [
                {
                    "storyline_label": "archived storyline",
                    "core_category": "archived",
                    "related_axial_code_ids": "AX1",
                    "storyline_summary": "old summary",
                    "boundary_or_tension_notes": "old tension",
                }
            ],
        )
        save_json(
            round2_dir / "selective_codes_auto_round2.json",
            [
                {
                    "storyline_label": "current storyline",
                    "core_category": "current",
                    "related_axial_code_ids": "AX2",
                    "storyline_summary": "new summary",
                    "boundary_or_tension_notes": "new tension",
                }
            ],
        )
        self.store.save_selective_codes(
            [
                {
                    "round_id": "round1",
                    "selective_auto_path": str(round1_dir / "selective_codes_auto_round1.xlsx"),
                    "selective_summary_path": str(round1_dir / "selective_storyline_auto_round1.md"),
                    "selective_human_path": str(round1_dir / "selective_codes_human_round1.xlsx"),
                    "selective_diff_path": str(round1_dir / "selective_diff_round1.xlsx"),
                    "selective_started": True,
                    "selective_trust_status": "archived_demo",
                },
                {
                    "round_id": "round2",
                    "selective_auto_path": str(round2_dir / "selective_codes_auto_round2.xlsx"),
                    "selective_summary_path": str(round2_dir / "selective_storyline_auto_round2.md"),
                    "selective_human_path": str(round2_dir / "selective_codes_human_round2.xlsx"),
                    "selective_diff_path": str(round2_dir / "selective_diff_round2.xlsx"),
                    "selective_started": True,
                    "selective_codes_human_confirmed": True,
                    "selective_trust_status": "human_confirmed",
                },
            ]
        )

        initialize_wiki(self.paths)
        refresh_storyline_candidates(self.paths, self.store)
        text = self.paths.storyline_candidates_path().read_text(encoding="utf-8")

        self.assertIn("current storyline", text)
        self.assertIn("round2", text)
        self.assertNotIn("archived storyline", text)
        self.assertNotIn("round1", text)

    def test_build_open_review_notes_mentions_source_and_checklist(self) -> None:
        from gtcoder.coding import build_open_review_notes

        notes = build_open_review_notes(
            interview_id="audio_test_001",
            transcript_human_path="D:/workspace/audio_test_001/audio_test_001_dialogue_human.txt",
            rows=[
                {
                    "segment_id": "audio_test_001_SEG001",
                    "raw_text": "I watched what others were doing before deciding whether to speak.",
                    "open_code_label": "先观察他人反应再决定自己怎么做",
                    "open_code_notes": "style-aware",
                    "evidence_span": "watched what others were doing",
                }
            ],
        )

        self.assertIn("audio_test_001", notes)
        self.assertIn("Human Review Checklist", notes)
        self.assertIn("audio_test_001_dialogue_human.txt", notes)
        self.assertIn("先观察他人反应再决定自己怎么做", notes)

    def test_style_context_prefers_curated_selective_cases(self) -> None:
        from gtcoder.style import build_stage_style_context

        self.paths.selective_style_rules_path().write_text(
            "# Selective Coding Style Rules\n\n## New Rules This Round\n\n- \u4e3b\u7ebf\u5019\u9009\u4f18\u5148\u3002\n",
            encoding="utf-8",
        )
        self.paths.selective_standard_v2_path().write_text(
            "# \u9009\u62e9\u6027\u7f16\u7801\u6807\u51c6\uff08Selective Coding Standard, SCS\uff09v2\n\n"
            "## \u5341\u56db\u3001\u7ed9 Codex \u7684\u4e00\u53e5\u6267\u884c\u8bf4\u660e\n\n"
            "- \u8f93\u51fa\u5e94\u4f18\u5148\u5f62\u6210\u4e3b\u7ebf\u5019\u9009\u3002\n",
            encoding="utf-8",
        )
        self.paths.few_shot_cases_path().write_text(
            "# Few-Shot Cases\n\n"
            "## Selective Coding Cases\n\n"
            "### 1. roundS_SC001\n\n"
            "- Raw: 匿名环境下的行为选择 | 总结了匿名与行为之间的关系。\n"
            "- Preferred label: 匿名掩护下的风险权衡与行为分流\n"
            "- Note: 从事件进入、风险判断到行为分流的动态过程。\n"
            "- Change type: summary_to_storyline\n"
            "- Source: selective_diff_roundS.json\n",
            encoding="utf-8",
        )

        context = build_stage_style_context("selective", self.paths, self.store)

        self.assertTrue(context.examples)
        self.assertEqual(context.examples[0].preferred_label, "匿名掩护下的风险权衡与行为分流")
        self.assertIn("few_shot_cases.md", context.examples[0].origin)

    def test_few_shot_retrieval_prefers_change_type_aligned_examples(self) -> None:
        from gtcoder.style import StageStyleContext, StyleExample, build_few_shot_package

        context = StageStyleContext(
            stage="open",
            rules=["保留张力", "补回情境"],
            examples=[
                StyleExample(
                    source_text="其实我想帮她，但又怕他们转头来骂我。",
                    preferred_label="想帮但因担心被围攻而退缩",
                    note="changed",
                    origin="open_diff_a.json",
                    tags=("lost_tension_restored",),
                ),
                StyleExample(
                    source_text="大家都点赞，我也就顺手点了一个。",
                    preferred_label="在群体风向推动下顺势参与",
                    note="changed",
                    origin="open_diff_b.json",
                    tags=("topic_to_process",),
                ),
            ],
            signals={"preserve_tension"},
        )

        package = build_few_shot_package("其实我想帮她，但又怕他们转头来骂我。", context, max_examples=2)

        self.assertEqual(package.examples[0].example.preferred_label, "想帮但因担心被围攻而退缩")


    def test_learning_review_rows_gate_low_quality_reasons(self) -> None:
        from gtcoder.coding import generate_open_learning_review_rows

        rows = generate_open_learning_review_rows(
            [
                {
                    "segment_id": "I001_SEG001",
                    "raw_text": "I wanted to help, but I was afraid they would attack me.",
                    "auto_open_code": "helping intention",
                    "human_open_code": "wanted to help but backed away because of retaliation risk",
                    "changed_flag": True,
                    "change_type": "lost_tension_restored",
                    "change_note": "",
                },
                {
                    "segment_id": "I001_SEG002",
                    "raw_text": "I sent her a private message to comfort her.",
                    "auto_open_code": "private support",
                    "human_open_code": "provided low-visibility support in a private channel",
                    "changed_flag": True,
                    "change_type": "context_restored",
                    "change_note": "Restores the private-channel context because this was not public intervention.",
                },
            ]
        )

        self.assertEqual(rows[0]["learning_recommendation"], "hold_for_human_review")
        self.assertEqual(rows[0]["reason_quality"], "missing")
        self.assertEqual(rows[1]["learning_recommendation"], "learnable")
        self.assertEqual(rows[1]["detected_change_type"], "context_restored")

    def test_initialize_wiki_adds_comparative_memo_pages(self) -> None:
        from gtcoder.wiki import refresh_all_wiki
        from gtcoder.wiki_utils import lint_wiki

        refresh_all_wiki(self.paths, self.store)

        self.assertTrue(self.paths.cross_interview_comparisons_path().exists())
        self.assertTrue(self.paths.category_evolution_memos_path().exists())
        self.assertTrue(self.paths.negative_cases_path().exists())
        self.assertTrue(self.paths.saturation_tracker_path().exists())
        self.assertTrue(self.paths.researcher_decisions_path().exists())
        issues = lint_wiki(self.paths)
        new_page_names = {
            "cross_interview_comparisons.md",
            "category_evolution_memos.md",
            "negative_cases.md",
            "saturation_tracker.md",
            "researcher_decisions.md",
        }
        self.assertFalse([issue for issue in issues if issue["page"] in new_page_names])

    def test_learning_review_packet_sorts_candidates_by_learning_risk(self) -> None:
        from gtcoder.audit import build_learning_review_packet

        packet = build_learning_review_packet(
            stage="open",
            artifact_id="interview_001",
            rows=[
                {
                    "segment_id": "I001_SEG001",
                    "raw_text": "I sent a private message instead of speaking in the group.",
                    "auto_open_code": "support",
                    "human_open_code": "low-visibility support in a private channel",
                    "detected_change_type": "context_restored",
                    "learning_recommendation": "learnable",
                    "learning_note": "Context was restored from the human revision.",
                },
                {
                    "segment_id": "I001_SEG002",
                    "raw_text": "I am not sure what happened.",
                    "auto_open_code": "unclear",
                    "human_open_code": "unclear",
                    "detected_change_type": "unchanged",
                    "learning_recommendation": "memo_only",
                },
                {
                    "segment_id": "I001_SEG003",
                    "raw_text": "I wanted to help, but I was afraid.",
                    "auto_open_code": "helping",
                    "human_open_code": "wanted to help but withdrew because of risk",
                    "detected_change_type": "lost_tension_restored",
                    "learning_recommendation": "hold_for_human_review",
                },
            ],
        )

        self.assertIn("# Learning Review Packet", packet)
        self.assertIn("## Recommended to learn", packet)
        self.assertIn("## Keep as candidate", packet)
        self.assertIn("## Not recommended for learning", packet)
        self.assertIn("context_restored", packet)
        self.assertIn("scope: batch", packet)
        self.assertIn("style_rule", packet)
        self.assertIn("style anchor, not label mapping", packet)

    def test_knowledge_change_preview_requires_human_learning_decision(self) -> None:
        from gtcoder.audit import build_knowledge_change_preview

        interview_dir = self.paths.interview_dir("interview_001")
        interview_dir.mkdir(parents=True, exist_ok=True)
        review_path = interview_dir / "open_learning_review_interview_001.json"
        save_json(
            review_path,
            [
                {
                    "segment_id": "I001_SEG001",
                    "detected_change_type": "context_restored",
                    "learning_recommendation": "learnable",
                    "human_learning_decision": "accept",
                    "learning_note": "Use context-aware process labels.",
                },
                {
                    "segment_id": "I001_SEG002",
                    "detected_change_type": "topic_to_process",
                    "learning_recommendation": "learnable",
                    "human_learning_decision": "",
                    "learning_note": "No human gate yet.",
                },
            ],
        )
        self.store.save_open_codes(
            [
                {
                    "interview_id": "interview_001",
                    "open_learning_review_json_path": str(review_path),
                }
            ]
        )

        preview = build_knowledge_change_preview(self.paths, self.store)

        self.assertIn("# Knowledge Change Preview", preview)
        self.assertIn("## Will add", preview)
        self.assertIn("I001_SEG001", preview)
        self.assertIn("## Will skip", preview)
        self.assertIn("I001_SEG002", preview)
        self.assertIn("No human learning decision", preview)
        self.assertIn("## High risk changes", preview)

    def test_knowledge_influence_report_records_context_and_open_candidates(self) -> None:
        from gtcoder.audit import build_knowledge_influence_report
        from gtcoder.style import StageStyleContext, StyleExample

        report = build_knowledge_influence_report(
            stage="open",
            artifact_id="interview_001",
            style_context=StageStyleContext(
                stage="open",
                rules=["Prefer process-oriented labels."],
                examples=[
                    StyleExample(
                        source_text="I wanted to help, but I was afraid.",
                        preferred_label="wanted to help but withdrew because of risk",
                        note="lost tension restored",
                        origin="few_shot_cases.md",
                        tags=("lost_tension_restored",),
                    )
                ],
                signals={"preserve_tension"},
            ),
            generated_rows=[
                {
                    "open_code_label": "checked group mood before speaking",
                    "open_code_notes": "Style-aware few-shot matched from few_shot_cases.md",
                },
                {
                    "open_code_label": "new platform-specific workaround",
                    "open_code_notes": "No close style anchor was found.",
                },
            ],
        )

        self.assertEqual(report["stage"], "open")
        self.assertEqual(report["artifact_id"], "interview_001")
        self.assertEqual(report["used_style_rules"], ["Prefer process-oriented labels."])
        self.assertEqual(report["used_few_shot_cases"][0]["origin"], "few_shot_cases.md")
        self.assertIn("new platform-specific workaround", report["new_candidate_codes"])
        self.assertTrue(report["possible_overfit_warnings"])


if __name__ == "__main__":
    unittest.main()
