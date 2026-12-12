# -*- coding: utf-8 -*-
"""更新事务：新目录暂存→完整性检查→生成页面→发布标记；不覆盖原数据。"""
import argparse
import datetime
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from stable_data import data_dir, enrich, identity, validate_fda
ROOT = Path(__file__).resolve().parents[1]


def load(path, default=None):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else default


def _standard_codes(text):
    """提取可核对的标准号；统一全角/长横线和空白，不按子串猜测。"""
    import re
    pattern = re.compile(r'(?<![A-Z0-9])[A-Z]{1,5}(?:/[A-Z]+)?\s*\d+(?:\.\d+)*[-－—]\d{4}(?!\d)', re.I)
    return {re.sub(r'\s+', '', match.group(0)).replace('－', '-').replace('—', '-').upper()
            for match in pattern.finditer(text or '')}


def retain_future_replaced_current(root, current, target, today=None):
    """仅当官方新版详情明确替代且实施日在未来时，保留仍现行的旧目录与详情。"""
    root, current, target = Path(root), Path(current), Path(target)
    today = today or datetime.date.today().isoformat()
    old_rows = load(current / 'catalog.json', [])
    new_rows = load(target / 'catalog.json', [])
    old_details = load(current / 'catalog_detail.json', {})
    new_details = load(target / 'catalog_detail.json', {})
    present = {(row.get('url'), row.get('code')) for row in new_rows}
    replacements = {}
    for row in new_rows:
        detail = new_details.get(row.get('code'), {})
        act = row.get('act', '')
        if row.get('status') != '即将实施' or not act or act <= today:
            continue
        for code in _standard_codes(detail.get('replaced', '')):
            replacements.setdefault(code, []).append(row)
    retained = []
    for row in old_rows:
        key = (row.get('url'), row.get('code'))
        if key in present or row.get('status') != '现行':
            continue
        old_code = next(iter(_standard_codes(row.get('code', ''))), None)
        matches = replacements.get(old_code, []) if old_code else []
        if len(matches) != 1:
            continue
        # 保留原状态、日期、链接及详情；新版本仍作为独立的即将实施记录。
        new_rows.append(row)
        present.add(key)
        if row.get('code') in old_details and row.get('code') not in new_details:
            new_details[row['code']] = old_details[row['code']]
        retained.append(row['code'])
    if retained:
        (target / 'catalog.json').write_text(json.dumps(new_rows, ensure_ascii=False, indent=1), encoding='utf-8')
        (target / 'catalog_detail.json').write_text(json.dumps(new_details, ensure_ascii=False, indent=1), encoding='utf-8')
    return retained


def create_stage(root=ROOT):
    root = Path(root)
    current = Path(data_dir(root))
    target = root / 'data' / 'runs' / datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    target.mkdir(parents=True)
    if current.exists():
        for p in current.iterdir():
            if p.is_file() and p.suffix == '.json':
                shutil.copy2(p, target / p.name)
    seed = root / 'references' / 'zh2en_seed.json'
    if not (target / 'zh2en.json').exists() and seed.exists():
        shutil.copy2(seed, target / 'zh2en.json')
    return current, target


def gate(current, target):
    for name in ('catalog.json', 'history.json', 'drafts.json', 'support.json'):
        old, new = load(current / name, []), load(target / name, [])
        if not isinstance(new, list) or not new:
            raise ValueError(name + ' 为空或格式不正确，停止发布')
        # 对减少逐条核实，不能把正常退出码当成完整数据。
        if len(new) < len(old):
            raise ValueError(f'{name} 条数减少 {len(old)} → {len(new)}，需核实后再发布')
        old_keys = {(r.get('url'), r.get('code')) for r in old}
        new_keys = {(r.get('url'), r.get('code')) for r in new}
        if old_keys - new_keys:
            raise ValueError(f'{name} 有旧记录消失，需核实替代/撤销后再发布')
    old_details = load(current / 'catalog_detail.json', {})
    new_details = load(target / 'catalog_detail.json', {})
    for code, fields in old_details.items():
        for field in ('scope', 'ics', 'ccs', 'tc', 'adopt'):
            if fields.get(field) and not new_details.get(code, {}).get(field):
                raise ValueError(f'中国标准详情丢失：{code} / {field}')
    old = enrich(load(current / 'fda_rows.json', []))
    new = enrich(load(target / 'fda_rows.json', []), old)
    baseline = load(ROOT / 'references' / 'fda_enrichment.json', [])
    report = validate_fda(new, baseline + old)
    if not load(target / 'zh2en.json', {}):
        raise ValueError('中文检索词典缺失，停止发布')
    (target / 'fda_rows.json').write_text(json.dumps(new, ensure_ascii=False, indent=1), encoding='utf-8')
    return report


def execute(market='all', only=None, build=False, repair=False, open_page=False):
    current, target = create_stage()
    env = dict(os.environ, STANDARDS_DATA_DIR=str(target), PYTHONUTF8='1')

    def call(name, args=()):
        print('\n=== ' + name + ' ===', flush=True)
        result = subprocess.run([sys.executable, '-B', str(ROOT / 'scripts' / name)] + list(args), cwd=ROOT, env=env)
        if result.returncode:
            raise RuntimeError(name + ' 失败；原数据与原页面保留')
    try:
        if repair:
            # 原始响应是真实历史抓取，不发网络请求；修复同号误去重及增强资料脱落。
            from fetch_fda import _parse_fda_list
            raw = current / 'raw' / 'fda_list.html'
            if not raw.exists():
                raw = ROOT / 'data' / 'raw' / 'fda_list.html'
            text = raw.read_text(encoding='utf-8', errors='replace')
            import re
            found = re.search(r'([\d,]+)\s+Results?', text, re.I)
            rows = _parse_fda_list(text)
            if not found or len(rows) != int(found.group(1).replace(',', '')):
                raise ValueError('历史原始FDA列表不完整，不能修复')
            for r in rows:
                r.pop('_date_of_entry_raw', None)
            (target / 'fda_rows.json').write_text(json.dumps(enrich(rows), ensure_ascii=False, indent=1), encoding='utf-8')
        elif not build:
            if market in ('nmpa', 'all'):
                if only != 'detail':
                    for src in ([only] if only and only != 'support' else ([] if only == 'support' else ['catalog', 'history', 'drafts'])):
                        call('fetch_all.py', ['--only', src])
                if only != 'support':
                    call('fetch_detail.py')
                # 支撑不是可有可无的临时补丁；常规中国更新必须运行。
                if not only or only == 'support':
                    call('fetch_support.py')
            if market in ('fda', 'all'):
                call('fetch_fda.py')
        retained = retain_future_replaced_current(ROOT, current, target)
        if retained:
            print('保留仍现行且新版尚未实施的标准：', '、'.join(retained), flush=True)
        report = gate(current, target)
        call('build_page.py')
        # 原子创建新标记；只有所有步骤成功后才切换当前数据，失败批次不被读取。
        with (target / '.published').open('x', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False)
        print('更新已验证并启用：', target, report)
        if open_page:
            pages = sorted(ROOT.glob('医械标准库_*.html'), key=lambda p: p.stat().st_mtime)
            if pages:
                import webbrowser
                webbrowser.open(pages[-1].as_uri())
        return 0
    except Exception as exc:
        print('更新已拦截：', exc, '\n未启用批次：', target)
        return 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--market', choices=['all', 'nmpa', 'fda'], default='all')
    ap.add_argument('--only', choices=['catalog', 'history', 'drafts', 'detail', 'support'])
    ap.add_argument('--build', action='store_true')
    ap.add_argument('--repair-existing', action='store_true')
    ap.add_argument('--open', action='store_true')
    a = ap.parse_args()
    return execute('nmpa' if a.only else a.market, a.only, a.build, a.repair_existing, a.open)

if __name__ == '__main__':
    sys.exit(main())
