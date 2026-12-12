# -*- coding: utf-8 -*-
"""离线回归：只在临时目录写测试数据，不更新真实数据。"""
import copy
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import fetch_fda


def example_list():
    # 最小测试夹具，不是真实抓取响应，也不写入用户数据。
    return '''<p>2 Results</p><table>
<tr><td>09/07/2026</td><td>Software/Informatics</td><td>1</td><td>Complete</td><td>ASTM</td><td>F2503-26</td><td><a href="detail.cfm?standard__identification_no=1">Title A</a></td></tr>
<tr><td>09/07/2026</td><td>General I (QS/RM)</td><td>2</td><td>Complete</td><td>ASTM</td><td>F2503-26</td><td><a href="detail.cfm?standard__identification_no=2">Title B</a></td></tr>
</table>'''


class FDAStability(unittest.TestCase):
    def test_parsed_identifier_and_chinese_category_key(self):
        rows = fetch_fda._parse_fda_list(example_list())
        self.assertEqual(rows[0]['code'], 'ASTM F2503-26')
        self.assertEqual(rows[0]['farea'], 'Software/ Informatics')
        self.assertEqual(rows[1]['farea'], 'General I (QS/ RM)')


    def invoke(self, mode='full', text=None, old=()):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            p = Path(tmp)
            rowsfile = p / 'fda_rows.json'
            rowsfile.write_text(json.dumps(list(old)), encoding='utf-8')
            before = rowsfile.read_bytes()
            with patch.multiple(fetch_fda, DATA=str(p), RAW=str(p / 'raw'), ROWS_FILE=str(rowsfile), STATE_FILE=str(p / 'state.json')), patch.object(fetch_fda, '_open', return_value=(text or example_list()).encode()):
                try:
                    result = fetch_fda.fetch_fda(mode)
                except Exception:
                    self.assertEqual(rowsfile.read_bytes(), before)
                    raise
            return result, json.loads(rowsfile.read_text()), sorted(x.name for x in p.iterdir())

    def old(self):
        rows = fetch_fda._parse_fda_list(example_list())
        for r in rows:
            r['scope'] = '测试说明：' + r['name']
        return rows

    def test_full_preserves_details_and_distinct_same_code(self):
        result, rows, _ = self.invoke(old=self.old())
        self.assertEqual(result['total_count'], 2)
        self.assertEqual([r['scope'] for r in rows], ['测试说明：Title A', '测试说明：Title B'])

    def test_same_date_new_record_is_not_lost(self):
        result, _, _ = self.invoke(mode='check', old=self.old()[:1])
        self.assertEqual(result['new_count'], 1)

    def test_check_is_readonly(self):
        result, rows, names = self.invoke(mode='check', old=self.old())
        self.assertEqual(result['new_count'], 0)
        self.assertEqual(names, ['fda_rows.json'])

    def test_incomplete_response_refused_without_write(self):
        with self.assertRaisesRegex(RuntimeError, '未抓全'):
            self.invoke(text=example_list().replace('2 Results', '3 Results'), old=self.old())

    def test_deleted_record_refused_without_write(self):
        old = self.old()
        extra = dict(old[0], url=old[0]['url'].replace('=1', '=9'))
        with self.assertRaisesRegex(ValueError, '减少'):
            self.invoke(old=old + [extra])

    def test_new_missing_chinese_refused_without_write(self):
        with self.assertRaisesRegex(ValueError, '缺中文说明'):
            self.invoke(old=[])

    def test_unknown_category_refused_without_write(self):
        with self.assertRaisesRegex(ValueError, '未配置'):
            self.invoke(text=example_list().replace('Software/Informatics', 'Unknown'), old=self.old())

    def test_reference_assets_are_portable_and_minimal(self):
        from stable_data import identity
        rows = json.loads((ROOT / 'references/fda_enrichment.json').read_text(encoding='utf-8'))
        self.assertEqual(len(rows), 1738)
        self.assertEqual(len({identity(r) for r in rows}), 1738)
        self.assertEqual(sum(bool(r.get('scope')) for r in rows), 1695)
        self.assertTrue(all(set(r) <= {'url', 'scope', 'dev', 'notrec'} for r in rows))
        self.assertEqual(len(json.loads((ROOT / 'references/zh2en_seed.json').read_text(encoding='utf-8'))), 187)

    def test_network_uses_recipient_configuration(self):
        from unittest.mock import MagicMock
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b'fixture'
        opener = MagicMock()
        opener.open.return_value = response
        with patch.object(fetch_fda.urllib.request, 'ProxyHandler') as handler, patch.object(fetch_fda.urllib.request, 'build_opener', return_value=opener):
            self.assertEqual(fetch_fda._open('https://example.invalid'), b'fixture')
            handler.assert_called_once_with()

    def test_support_pagination_and_incomplete_guard(self):
        import fetch_support
        with patch.object(fetch_support, 'fetch_json', side_effect=[{'rows': [{'id': '1'}], 'total': 2}, {'rows': [{'id': '2'}], 'total': 2}]), patch.object(fetch_support.time, 'sleep'):
            rows, total = fetch_support.search('191')
            self.assertEqual((len(rows), total), (2, 2))
        with patch.object(fetch_support, 'fetch_json', side_effect=[{'rows': [{'id': '1'}], 'total': 2}, {'rows': [], 'total': 2}]), patch.object(fetch_support.time, 'sleep'):
            with self.assertRaisesRegex(RuntimeError, '未抓全'):
                fetch_support.search('191')

    def test_future_replacements_keep_current_records_and_details(self):
        import safe_update
        old_rows = [
            {'code': 'GB 12260-2017', 'status': '现行', 'act': '2019-07-01', 'url': 'old-1'},
            {'code': 'GB 12263-2017', 'status': '现行', 'act': '2019-07-01', 'url': 'old-2'},
            {'code': 'GB/T 29791.1-2013', 'status': '现行', 'act': '2014-02-01', 'url': 'old-3'},
            {'code': 'GB/T 29791.4-2013', 'status': '现行', 'act': '2014-02-01', 'url': 'old-4'},
            {'code': 'GB/T 29791.5-2013', 'status': '现行', 'act': '2014-02-01', 'url': 'old-5'},
            {'code': 'GB/T 18990-2008', 'status': '现行', 'act': '2009-10-01', 'url': 'old-6'},
        ]
        replacements = [
            'GB 12260—2017', 'GB 12263—2017', 'GB/T 29791.1—2013',
            'GB/T 29791.4—2013', 'GB/T 29791.5—2013', 'GB/T 18990—2008',
        ]
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            root = Path(tmp)
            current, target = root / 'current', root / 'target'
            current.mkdir(); target.mkdir()
            (current / 'catalog.json').write_text(json.dumps(old_rows), encoding='utf-8')
            old_details = {r['code']: {'scope': '旧版适用范围：' + r['code']} for r in old_rows}
            (current / 'catalog_detail.json').write_text(json.dumps(old_details), encoding='utf-8')
            new_rows = [{'code': 'NEW-' + str(i), 'status': '即将实施', 'act': '2029-12-01', 'url': 'new-' + str(i)} for i in range(6)]
            (target / 'catalog.json').write_text(json.dumps(new_rows), encoding='utf-8')
            (target / 'catalog_detail.json').write_text(json.dumps({r['code']: {'replaced': replacements[i]} for i, r in enumerate(new_rows)}), encoding='utf-8')
            retained = safe_update.retain_future_replaced_current(root, current, target, today='2026-12-12')
            final_rows = json.loads((target / 'catalog.json').read_text(encoding='utf-8'))
            final_details = json.loads((target / 'catalog_detail.json').read_text(encoding='utf-8'))
            self.assertEqual(len(retained), 6)
            self.assertEqual({r['code'] for r in final_rows if r['status'] == '现行'}, {r['code'] for r in old_rows})
            self.assertEqual(len(final_rows), 12)
            self.assertEqual(final_details[old_rows[0]['code']]['scope'], old_details[old_rows[0]['code']]['scope'])

    def test_unverified_or_effective_replacements_do_not_keep_old_records(self):
        import safe_update
        old = {'code': 'GB 1-2020', 'status': '现行', 'act': '2021-01-01', 'url': 'old'}
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            root = Path(tmp); current = root / 'current'; target = root / 'target'
            current.mkdir(); target.mkdir()
            (current / 'catalog.json').write_text(json.dumps([old]), encoding='utf-8')
            (current / 'catalog_detail.json').write_text(json.dumps({old['code']: {'scope': 'old scope'}}), encoding='utf-8')
            incoming = {'code': 'GB 1-2026', 'status': '即将实施', 'act': '2027-01-01', 'url': 'new'}
            (target / 'catalog.json').write_text(json.dumps([incoming]), encoding='utf-8')
            (target / 'catalog_detail.json').write_text(json.dumps({incoming['code']: {'replaced': 'GB 1-2020'}}), encoding='utf-8')
            self.assertEqual(safe_update.retain_future_replaced_current(root, current, target, today='2027-01-01'), [])
            self.assertEqual(len(json.loads((target / 'catalog.json').read_text(encoding='utf-8'))), 1)

    def test_empty_source_gate_does_not_publish(self):
        import safe_update
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            root = Path(tmp)
            current, target = safe_update.create_stage(root)
            with self.assertRaisesRegex(ValueError, '为空'):
                safe_update.gate(current, target)
            self.assertFalse((target / '.published').exists())

    def test_update_failure_keeps_current_data(self):
        import safe_update
        from stable_data import data_dir
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            root = Path(tmp)
            safe_update_create = safe_update.create_stage
            with patch.object(safe_update, 'ROOT', root), patch.object(safe_update, 'create_stage', side_effect=lambda: safe_update_create(root)), patch.object(safe_update.subprocess, 'run', return_value=type('Result', (), {'returncode': 1})()):
                self.assertEqual(safe_update.execute(), 1)
            self.assertEqual(Path(data_dir(root)), root / 'data')

    def test_failed_stage_not_selected(self):
        from stable_data import data_dir
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            root = Path(tmp)
            pending = root / 'data/runs/20990101'
            pending.mkdir(parents=True)
            self.assertEqual(Path(data_dir(root)), root / 'data')
            (pending / '.published').write_text('{}')
            self.assertEqual(Path(data_dir(root)), pending)


if __name__ == '__main__':
    unittest.main(verbosity=2)