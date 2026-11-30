"""Agreed structural fields from an independent iztro 2.6.2 calculation.

Brightness now follows a pinned source table; calendar boundaries are checked
against the Hong Kong Observatory independently of iztro.
These fictional fixtures do not attest to a real person's L2 review.
"""
import json
from pathlib import Path
import sys
import re
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from paipan import generate_chart, MIAOWANG, MAIN_STARS_14, KUIYUE
from brightness import TABLE_VERSION
from score import build_from_birth, calculate


class IndependentReference(unittest.TestCase):
    def test_127_aligned_charts_agree_on_core_stars_and_palaces(self):
        path = Path(__file__).parent / 'fixtures/iztro-reference.json'
        refs = json.loads(path.read_text(encoding='utf-8'))
        self.assertEqual(len(refs), 128)
        compared = 0
        tracked = set(MAIN_STARS_14) | {
            '天魁', '天钺', '左辅', '右弼', '文昌', '文曲', '擎羊', '陀罗',
            '火星', '铃星', '地空', '地劫', '禄存'}
        for ref in refs:
            if ref['birth'] == '2024-02-04 10:00':
                # iztro's yearDivide=exact switches at the date boundary, whereas
                # this engine switches at the actual Lichun instant. See HKO test.
                continue
            compared += 1
            with self.subTest(birth=ref['birth']):
                chart = generate_chart(ref['birth'], gender=ref['gender'])
                z = chart['ziwei']
                self.assertEqual(z['mingong'], ref['ming'])
                self.assertEqual(z['shengong'], ref['shen'])
                self.assertEqual(z['wuxingju'], ref['ju'])
                for br, p in z['palaces'].items():
                    self.assertEqual(sorted(p['main_stars']), ref['palaces'][br]['stars'])
                    self.assertEqual(p['miaowang'], ref['palaces'][br]['brightness'])
                    got = {}
                    for label in p['stars']:
                        name = re.sub(r'化[禄权科忌]', '', label)
                        if name in tracked:
                            hua = re.search(r'化([禄权科忌])', label)
                            got[name] = hua.group(1) if hua else ''
                    want = {s['name']: s['mutagen'] for s in ref['palaces'][br]['all_stars']
                            if s['name'] in tracked}
                    self.assertEqual(got, want)
        self.assertEqual(compared, 127)

    def test_xin_year_kui_yue_positions(self):
        self.assertEqual(KUIYUE['辛'], ('午', '寅'))

    def test_hko_lichun_intraday_boundary(self):
        # HKO Almanac 2024: 4 February 16:27, UTC+8. Bracket minute precision.
        for time, year, month in [('10:00', '癸卯', '乙丑'),
                                  ('16:25', '癸卯', '乙丑'),
                                  ('16:29', '甲辰', '丙寅')]:
            chart = generate_chart('2024-02-04 ' + time, gender='female')
            self.assertEqual(chart['bazi']['pillars']['year'], year)
            self.assertEqual(chart['bazi']['pillars']['month'], month)

    def test_all_168_brightness_cells_match_pinned_upstream(self):
        source = json.loads((Path(__file__).parent / 'fixtures/brightness-source.json').read_text(encoding='utf-8'))
        self.assertEqual(len(source['brightness']), 14)
        for key, name in source['star_names'].items():
            self.assertEqual(len(source['brightness'][key]), 12)
            for branch, value in zip(source['branch_order'], source['brightness'][key]):
                self.assertEqual(MIAOWANG[name][branch], source['translation'][value])
        self.assertEqual(MIAOWANG['太阴']['寅'], '旺')
        self.assertEqual(MIAOWANG['巨门']['辰'], '陷')

    def test_hko_qingming_minute_boundary(self):
        # HKO 2023 April almanac: Qingming on 5 April at 09:13, UTC+8.
        # The almanac is minute precision; do not assert unsupported seconds.
        for time, month in [('09:12', '乙卯'), ('09:14', '丙辰'), ('14:00', '丙辰')]:
            with self.subTest(time=time):
                chart = generate_chart('2023-04-05 ' + time, gender='male')
                self.assertEqual(chart['bazi']['pillars']['month'], month)

    def test_corrected_scores_and_table_version_are_recorded(self):
        _, data = build_from_birth('2005-06-16 08:00', 'female', '2026-11-30', audit_tier='L1')
        result = calculate(data)
        self.assertEqual(data['conventions']['brightness_table'], TABLE_VERSION)
        self.assertEqual(result['data_version'], TABLE_VERSION)
        self.assertEqual(result['checks']['D4Z1']['value'], 1)
        # The reference has Taiyin in Yin (旺) and no 陷 Sun/Moon in this set.
        self.assertTrue(result['checks']['D5Z2']['positive'])
        self.assertFalse(result['checks']['D5Z2']['negative'])
        self.assertEqual(result['checks']['D5Z2']['value'], 1)
        self.assertEqual(result['dimensions']['D4']['score'], 2.5)
        self.assertEqual(result['dimensions']['D5']['score'], 4.0)

    def test_pillars_and_explicit_solar_term_disagreement(self):
        refs = json.loads((Path(__file__).parent / 'fixtures/iztro-reference.json').read_text(encoding='utf-8'))
        differences = []
        for ref in refs:
            pillars = list(generate_chart(ref['birth'], gender=ref['gender'])['bazi']['pillars'].values())
            if pillars != ref['pillars']:
                differences.append((ref['birth'], pillars, ref['pillars']))
        self.assertEqual(differences, [('2024-02-04 10:00',
                                       ['癸卯', '乙丑', '戊戌', '丁巳'],
                                       ['甲辰', '乙丑', '戊戌', '丁巳'])])


if __name__ == '__main__':
    unittest.main()
