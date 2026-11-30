"""Regression tests for public export and evidence-backed seals (synthetic only)."""
import copy
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from score import calculate, CHECK_IDS, build_from_birth
from render import render_h5_report, render_svg_card, validate_narrative
from test_score import fixture
from test_render import sample_narrative
from check_env import check_environment


def dual_fixture():
    data = fixture()
    data['conventions']['audit_tier'] = 'L2'
    data['evidence'] = {}
    for cid, check in data['checks'].items():
        ids = []
        for origin in ('local', 'external'):
            eid = cid + '-' + origin
            data['evidence'][eid] = dict(
                source=origin + ' synthetic provider', source_id=origin,
                locator=cid, value='Synthetic condition, not a real review',
                verified=True, origin=origin, check_id=cid,
                positive=check['positive'], negative=check['negative'])
            if origin == 'external':
                data['evidence'][eid].update(reviewer='synthetic-reviewer',
                                            reviewed_at='2026-11-30', artifact_sha256='a' * 64)
            ids.append(eid)
        check['evidence_ids'] = ids
    return data


class AuditSealRegression(unittest.TestCase):
    def test_complete_dual_evidence_can_issue_l2(self):
        self.assertEqual(calculate(dual_fixture())['audit_seal']['tier'], 'L2')

    def test_23_of_24_never_issues_l2(self):
        for cid in CHECK_IDS:
            data = dual_fixture()
            del data['checks'][cid]
            result = calculate(data)
            self.assertEqual(result['overall']['known_checks'], 23)
            self.assertEqual(result['audit_seal']['tier'], 'REVIEW')

    def test_claiming_l2_on_legacy_single_source_is_not_enough(self):
        data = fixture()
        data['conventions']['audit_tier'] = 'L2'
        self.assertEqual(calculate(data)['audit_seal']['tier'], 'REVIEW')

    def test_omitted_tier_never_infers_l2(self):
        self.assertEqual(calculate(fixture())['audit_seal']['tier'], 'UNVERIFIED')

    def test_missing_each_external_attestation_field_blocks_l2(self):
        for key in ('origin', 'source_id', 'check_id', 'positive', 'negative',
                    'reviewer', 'reviewed_at', 'artifact_sha256'):
            data = dual_fixture()
            del data['evidence']['D1B1-external'][key]
            self.assertEqual(calculate(data)['audit_seal']['tier'], 'REVIEW', key)

    def test_same_source_disguised_as_two_is_rejected(self):
        for key in ('source', 'source_id'):
            data = dual_fixture()
            data['evidence']['D1B1-external'][key] = ' ' + data['evidence']['D1B1-local'][key].upper() + ' '
            self.assertEqual(calculate(data)['audit_seal']['tier'], 'REVIEW')

    def test_disagreeing_and_unverified_evidence_blocks_l2(self):
        for changes in ({'positive': True}, {'verified': False}, {'artifact_sha256': 'bad'},
                        {'reviewed_at': 'yes'}):
            data = dual_fixture()
            data['evidence']['D1B1-external'].update(changes)
            self.assertEqual(calculate(data)['audit_seal']['tier'], 'REVIEW')

    def test_extra_disagreeing_source_is_not_cherry_picked(self):
        data = dual_fixture()
        data['evidence']['OTHER'] = dict(data['evidence']['D1B1-external'], positive=True)
        data['checks']['D1B1']['evidence_ids'].append('OTHER')
        result = calculate(data)
        self.assertEqual(result['audit_seal']['tier'], 'REVIEW')
        self.assertIsNone(result['checks']['D1B1']['value'])
        self.assertTrue(result['checks']['D1B1']['data_conflict'])

    def test_external_disagreement_also_blocks_l1(self):
        data = dual_fixture()
        data['conventions']['audit_tier'] = 'L1'
        data['evidence']['D1B1-external']['positive'] = True
        self.assertEqual(calculate(data)['audit_seal']['tier'], 'REVIEW')

    def test_unresolved_conflict_blocks_l2(self):
        data = dual_fixture()
        data['checks']['D2Z1']['data_conflict'] = True
        self.assertEqual(calculate(data)['audit_seal']['tier'], 'REVIEW')

    def test_unknown_hour_remains_l0(self):
        data = dual_fixture()
        data['conventions']['birth_time_known'] = False
        self.assertEqual(calculate(data)['audit_seal']['tier'], 'L0')

    def test_l1_cannot_be_upgraded_by_flag_or_verify_auto(self):
        for tier in ('L1', 'L2'):
            _, data = build_from_birth('2001-06-16 23:40', 'male', '2026-11-30',
                                       audit_tier=tier, verify_auto=True)
            data['conventions']['audit_tier'] = 'L2'
            self.assertEqual(calculate(data)['audit_seal']['tier'], 'REVIEW')

    def test_random_id_is_not_birth_derived(self):
        ids = [build_from_birth('2001-06-16 23:40', 'male', '2026-11-30')[1]['subject_id']
               for _ in range(2)]
        self.assertNotEqual(*ids)
        for sid in ids:
            self.assertRegex(sid, r'^anon-[0-9a-f]{32}$')

    def test_l1_missing_item_is_review(self):
        _, data = build_from_birth('2001-06-16 23:40', 'male', '2026-11-30', audit_tier='L1')
        del data['checks']['D1B1']
        self.assertEqual(calculate(data)['audit_seal']['tier'], 'REVIEW')


class PublicExportRegression(unittest.TestCase):
    def setUp(self):
        self.score = calculate(fixture())
        self.score['subject_id'] = '2001-06-16T23:40'
        self.narrative = sample_narrative()

    def both(self, **kwargs):
        return [render_svg_card(self.score, self.narrative),
                render_h5_report(self.score, self.narrative, **kwargs)]

    def test_missing_metadata_and_titles_never_falls_back_to_id(self):
        for field in ('title_tag', 'masked_title_tag', 'display_name'):
            self.narrative.pop(field, None)
        for output in self.both():
            self.assertNotIn('2001-06-16', output)
            self.assertNotIn('23:40', output)
            self.assertIn('匿名报告', output)

    def test_stale_masked_titles_are_not_trusted(self):
        self.score['subject_meta'] = dict(masked_meta_line=self.score['subject_id'],
                                         full_meta_line=self.score['subject_id'])
        self.narrative['masked_title_tag'] = self.score['subject_id']
        for output in self.both():
            self.assertNotIn('2001-06-16', output)

    def test_private_reasons_and_evidence_and_hash_are_not_embedded(self):
        self.score['checks']['D1B1']['reason'] = 'SECRET-REASON'
        self.score['evidence']['E1']['value'] = 'SECRET-EVIDENCE'
        self.score['input_digest'] = 'SECRET-DIGEST'
        for output in self.both():
            self.assertNotIn('SECRET-', output)

    def test_known_names_and_dates_in_free_text_are_scrubbed(self):
        self.score['subject_meta'] = {'display_name': '虚构姓名甲'}
        self.narrative['verdict'] = '虚构姓名甲，2001/06/16 23：40；2001年6月16日23时40分'
        for output in self.both():
            for token in ('虚构姓名甲', '2001', '23：40', '23时40'):
                self.assertNotIn(token, output)

    def test_private_is_explicit_and_still_contains_raw_data(self):
        output = render_h5_report(self.score, self.narrative, strip_private=False)
        self.assertIn('2001-06-16T23:40', output)
        self.assertIn('privacyToggle', output)
        for public in self.both():
            self.assertNotIn('privacyToggle', public)

    def test_legacy_strip_private_is_safe(self):
        for output in self.both(strip_private=True):
            self.assertNotIn('2001-06-16', output)

    def test_public_projection_does_not_modify_private_input(self):
        before = copy.deepcopy((self.score, self.narrative))
        self.both()
        self.assertEqual((self.score, self.narrative), before)

    def test_html_and_svg_escape_free_text(self):
        self.narrative['dimensions']['D1']['short_note'] = '<script>alert(1)</script>'
        for output in self.both():
            self.assertNotIn('<script>alert(1)</script>', output)
            self.assertIn('&lt;script&gt;', output)

    def test_safety_scan_covers_display_and_nested_fields(self):
        for field in ('display_name', 'masked_title_tag', 'boundary_extra'):
            narrative = sample_narrative()
            narrative[field] = '必死'
            with self.assertRaises(ValueError):
                validate_narrative(narrative, self.score)


class ReleaseConsistency(unittest.TestCase):
    def test_demo_from_unrelated_directory_with_spaces(self):
        demo = Path(__file__).resolve().parents[1] / 'scripts/demo.py'
        with tempfile.TemporaryDirectory(prefix='luck audit ') as tmp:
            result = subprocess.run([sys.executable, str(demo)], cwd=tmp,
                                    capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(result.returncode, 0, result.stderr)
            out = Path(tmp) / 'output/demo'
            score = json.loads((out / 'example-score.json').read_text(encoding='utf-8'))
            self.assertEqual(score['audit_seal']['tier'], 'L1')
            self.assertEqual(score['overall']['known_checks'], 24)
            html = (out / 'example-report.html').read_text(encoding='utf-8')
            self.assertNotIn('2001-06-16', html)
            self.assertNotIn('privacyToggle', html)
            self.assertTrue((out / 'example-card.svg').is_file())

    def test_cli_rejects_ambiguous_privacy_modes(self):
        render = Path(__file__).resolve().parents[1] / 'scripts/render.py'
        for args in (['--private', '--strip-private'], ['--show-birth-default']):
            result = subprocess.run([sys.executable, str(render), '--score', 'unused.json',
                                     '--narrative', 'unused.json'] + args, capture_output=True)
            self.assertEqual(result.returncode, 2)

    def test_documented_rules_match_ids_and_scoring_truth_table(self):
        rules = (Path(__file__).parents[1] / 'references/scoring-rules.md').read_text(encoding='utf-8')
        self.assertEqual(set(re.findall(r'^\| (D\d[BZ][12]) \|', rules, re.M)), CHECK_IDS)
        for pos, neg, expected in ((True, False, 1), (False, True, -1),
                                   (True, True, 0), (False, False, 0)):
            data = fixture()
            for check in data['checks'].values():
                check.update(positive=pos, negative=neg)
            out = calculate(data)
            self.assertEqual(out['overall']['mean_display'], f'{3 + 2 * expected:.1f}')
            self.assertEqual(out['checks']['D1B1']['mixed'], pos and neg)

    def test_dependency_version_mismatch_is_rejected(self):
        with patch('check_env.version', return_value='1.4.9'):
            with self.assertRaises(RuntimeError):
                check_environment()


if __name__ == '__main__':
    unittest.main()
