
""
import copy
import json
import re
from pathlib import Path

import os
ROOT = Path(__file__).resolve().parents[1]


def data_dir(root=None):
    ""
    if os.environ.get('STANDARDS_DATA_DIR'):
        return os.environ['STANDARDS_DATA_DIR']
    base = Path(root or ROOT) / 'data'
    runs = base / 'runs'
    good = sorted(p for p in runs.glob('*') if p.is_dir() and (p / '.published').is_file()) if runs.exists() else []
    return str(good[-1] if good else base)

FIELDS = ('scope', 'notrec', 'dev')
AREAS = ('Anesthesiology', 'Biocompatibility', 'Cardiovascular', 'Dental/ ENT',
         'General I (QS/ RM)', 'General II (ES/ EMC)',
         'General Plastic Surgery/ General Hospital', 'InVitro Diagnostics',
         'Materials', 'Nanotechnology', 'Neurology', 'ObGyn/ Gastroenterology/ Urology',
         'Ophthalmic', 'Orthopedic', 'Physical Medicine', 'Radiology',
         'Software/ Informatics', 'Sterility', 'Tissue Engineering')


def area_key(value):
    return re.sub(r'\s+', '', value or '').casefold()


def identity(row):
    url = row.get('url', '')
    match = re.search(r'standard__identification_no=(\d+)', url)
    if match:
        return 'FDA:' + match.group(1)
    
    return '|'.join(str(row.get(k, '')).strip() for k in ('sdo', 'code', 'name'))


def normalize(row):
    row = copy.deepcopy(row)
    code, org = row.get('code', '').strip(), row.get('sdo', '').strip()
    if org and code and not code.casefold().startswith(org.casefold() + ' '):
        
        if not code.casefold().startswith(org.casefold()):
            code = org + ' ' + code
    row['code'] = code
    mapping = {area_key(x): x for x in AREAS}
    row['farea'] = mapping.get(area_key(row.get('farea')), row.get('farea', ''))
    return row


def enrich(rows, previous=(), root=None):
    root = Path(root or ROOT)
    reference = root / 'references' / 'fda_enrichment.json'
    known = json.loads(reference.read_text(encoding='utf-8')) if reference.exists() else []
    index = {}
    for row in list(known) + list(previous):
        key = identity(row)
        dest = index.setdefault(key, {})
        for field in FIELDS:
            if row.get(field):
                dest[field] = row[field]
    result = []
    for raw in rows:
        row = normalize(raw)
        
        for field, value in index.get(identity(row), {}).items():
            if not row.get(field):
                row[field] = copy.deepcopy(value)
        result.append(row)
    return result


def validate_fda(rows, previous=()):
    ids = [identity(row) for row in rows]
    if len(ids) != len(set(ids)):
        raise ValueError('FDA 官方记录ID重复，停止生成')
    if not rows:
        raise ValueError('FDA 数据为空，停止更新')
    
    missing = {identity(r) for r in previous} - set(ids)
    if missing:
        raise ValueError('FDA 官方记录减少，需核实后处理：' + ', '.join(sorted(missing)))
    unknown = sorted({r.get('farea', '') for r in rows} - set(AREAS))
    if unknown:
        raise ValueError('FDA 出现未配置的领域：' + ', '.join(unknown))
    unexplained = [r['code'] for r in rows if not r.get('scope')]
    baseline = {identity(r) for r in previous if not r.get('scope')}
    newly_missing = [r['code'] for r in rows if not r.get('scope') and identity(r) not in baseline]
    if newly_missing:
        raise ValueError('FDA 新记录缺中文说明，先完成审核再生成：' + '、'.join(newly_missing[:12]))
    return {'total': len(rows), 'scope': len(rows) - len(unexplained), 'without_scope': len(unexplained)}
