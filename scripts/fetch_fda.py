
""











import argparse
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime
from stable_data import enrich, identity, normalize, validate_fda

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from stable_data import data_dir
DATA = data_dir()
RAW = os.path.join(DATA, "raw")
STATE_FILE = os.path.join(DATA, "fda_state.json")
ROWS_FILE = os.path.join(DATA, "fda_rows.json")

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
FDA_URL = "https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfStandards/results.cfm"

PARAMS = "start_search=1&pagenum=2000&sortcolumn=rndd&title=&organization=&productcode=&recognitionnumber=&referencenumber=&regulationnumber=&category=&effectivedatefrom=&effectivedateto="


def _open(url, timeout=90, retries=3):
    headers = {"User-Agent": UA}
    opener = urllib.request.build_opener(urllib.request.ProxyHandler())
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=headers)
            with opener.open(req, timeout=timeout) as response:
                return response.read()
        except Exception as exc:
            last = exc
            time.sleep(2)
    raise last


def _parse_fda_list(html_text):
    ""





















    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", html_text, re.S | re.I):
        cells = [html.unescape(re.sub(r"<[^>]+>", "", td)).strip() 
                 for td in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S | re.I)]
        if len(cells) != 7:
            continue
        
        if cells[0] == "Date of Entry" or cells[1] == "Specialty Task Group Area":
            continue
        
        detail_url = ""
        m = re.search(r'detail\.cfm\?standard__identification_no=(\d+)', tr, re.I)
        if m:
            detail_url = f"https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfStandards/detail.cfm?standard__identification_no={m.group(1)}"
        
        
        date_obj = _parse_date(cells[0])
        date_str = date_obj.strftime("%Y-%m-%d") if date_obj else cells[0]
        
        rows.append({
            "market": "FDA",
            "code": cells[5],  
            "name": cells[6],  
            "scope": "",       
            "url": detail_url,
            "status": "",      
            "farea": cells[1], 
            "sdo": cells[4],   
            "ext": cells[3],   
            "notrec": "",      
            "dev": [],         
            "d": date_str,     
            "_date_of_entry_raw": cells[0],  
        })
    return [normalize(row) for row in rows]


def _parse_date(s):
    ""





    if not s:
        return None
    try:
        return datetime.strptime(s, "%m/%d/%Y")
    except Exception:  
        pass
    try:
        return datetime.strptime(s, "%Y-%m-%d")
    except Exception:  
        return None


def _load_state():
    ""
    if not os.path.exists(STATE_FILE):
        return {"last_date_of_entry": None, "last_fetch_time": None}
    with open(STATE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_state(max_date_str):
    ""
    os.makedirs(DATA, exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump({
            "last_date_of_entry": max_date_str,
            "last_fetch_time": datetime.now().isoformat(),
        }, f, ensure_ascii=False, indent=2)
    print(f"  状态已更新：{STATE_FILE}")


def _load_rows():
    ""
    if not os.path.exists(ROWS_FILE):
        return []
    with open(ROWS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_rows(rows):
    ""
    os.makedirs(DATA, exist_ok=True)
    with open(ROWS_FILE, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    print(f"  写出 {ROWS_FILE}（{len(rows)} 条）")


def fetch_fda(mode="incremental"):
    ""














    print(f"[FDA] 抓取《认可共识标准清单》（模式：{mode}）")
    url = f"{FDA_URL}?{PARAMS}"
    raw = _open(url)
    text = raw.decode("utf-8", errors="ignore")
    
    
    all_rows = _parse_fda_list(text)
    if not all_rows:
        raise RuntimeError("FDA 列表解析为空，可能页面结构变化或请求失败")
    
    
    total_match = re.search(r"([\d,]+)\s+Results?", text, re.I)
    if not total_match:
        raise RuntimeError("FDA 页面声明总数缺失，不能确认完整性")
    declared_total = int(total_match.group(1).replace(',', ''))
    if len(all_rows) != declared_total:
        raise RuntimeError(f"FDA 未抓全：解析 {len(all_rows)} / 声明 {declared_total}，不写数据")
    
    print(f"  列表页声明：{declared_total} 条，实际解析：{len(all_rows)} 条")
    
    
    valid_dates = [(r["_date_of_entry_raw"], _parse_date(r["_date_of_entry_raw"])) for r in all_rows]
    valid_dates = [(s, d) for s, d in valid_dates if d is not None]
    if not valid_dates:
        raise RuntimeError("列表中没有有效的 Date of Entry，无法做增量")
    max_date_str, max_date_obj = max(valid_dates, key=lambda x: x[1])
    
    
    
    old_rows = _load_rows()
    old_ids = {identity(r) for r in old_rows}
    new_rows = [r for r in all_rows if identity(r) not in old_ids]
    merged_rows = enrich(all_rows, old_rows)
    merged_rows.sort(key=lambda x: _parse_date(x.get('_date_of_entry_raw') or x.get('d')) or datetime.min, reverse=True)
    new_items_sorted = sorted(new_rows, key=lambda x: _parse_date(x.get('_date_of_entry_raw')) or datetime.min, reverse=True)
    for r in merged_rows + new_items_sorted:
        r.pop('_date_of_entry_raw', None)
    result = {'new_count': len(new_rows), 'total_count': len(merged_rows),
              'new_items': new_items_sorted, 'max_date': max_date_str}
    if mode == 'check':
        print(f"  仅检查模式：发现 {len(new_rows)} 条新增，不写文件")
        return result
    ref = os.path.join(HERE, 'references', 'fda_enrichment.json')
    with open(ref, encoding='utf-8') as f:
        baseline = json.load(f)
    
    present_ids = {identity(x) for x in merged_rows}
    relevant = [r for r in baseline if identity(r) in present_ids]
    validate_fda(merged_rows, relevant + enrich(old_rows))
    os.makedirs(RAW, exist_ok=True)
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    with open(os.path.join(RAW, f'fda_list_{stamp}.html'), 'xb') as f:
        f.write(raw)
    _save_rows(merged_rows)
    _save_state(max_date_str)
    return result


def main():
    ap = argparse.ArgumentParser(description="FDA 认可标准 · 全量 / 增量抓取")
    ap.add_argument("--full", action="store_true", help="强制全量抓取（覆盖本地库）")
    ap.add_argument("--check", action="store_true", help="只检查有没有更新，不写文件")
    a = ap.parse_args()
    
    mode = "full" if a.full else ("check" if a.check else "incremental")
    
    try:
        result = fetch_fda(mode)
        print(f"\n完成：新增 {result['new_count']} 条，当前共 {result['total_count']} 条")
        if result["new_count"] > 0:
            print(f"最新一批（Date of Entry = {result['max_date']}）：")
            for r in result["new_items"][:5]:
                print(f"  - {r['code']} {r['name'][:60]}")
            if result["new_count"] > 5:
                print(f"  ... 还有 {result['new_count'] - 5} 条")
    except Exception as e:  
        print(f"[错误] {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
