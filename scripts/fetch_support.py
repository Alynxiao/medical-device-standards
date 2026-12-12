
""

















import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from stable_data import data_dir
DATA = data_dir()
API = "https://std.samr.gov.cn/gb/search/gbQueryPage"
DETAIL = "https://std.samr.gov.cn/gb/search/gbDetailed?id="
HDR = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "Referer": "https://std.samr.gov.cn/gb/search/gbQueryPage",
    "X-Requested-With": "XMLHttpRequest",
}


SEGMENTS = [
    
    ("4857",   "运输包装", "运输包装件基本试验（跌落、堆码、振动、冲击）"),
    ("5398",   "运输包装", "运输包装件 堆码试验"),
    ("35774",  "运输包装", "运输包装件 温湿度调节"),
    ("1040",   "材料力学", "塑料 拉伸性能"),
    ("1041",   "材料力学", "塑料 压缩性能"),
    ("9341",   "材料力学", "塑料 弯曲性能"),
    ("2918",   "材料力学", "塑料试样状态调节与试验标准环境"),
    ("228.1",  "材料力学", "金属材料 拉伸试验 室温法"),
    ("7314",   "材料力学", "金属材料 室温压缩试验"),
    ("4234",   "原材料",   "外科植入物 金属材料"),
    ("13810",  "原材料",   "外科植入物用钛及钛合金加工材"),
    ("19701",  "原材料",   "外科植入物 超高分子量聚乙烯"),
    ("14233",  "化学表征", "医用输液、输血、注射器具检验方法"),
    ("18280",  "灭菌",     "医疗保健产品灭菌 辐射"),
    
    ("6682",   "实验室用水", "分析实验室用水规格和试验方法"),
    ("191",    "包装标识",   "包装储运图示标志"),
    ("4340",   "材料力学",   "金属材料 维氏硬度试验"),
    ("21415",  "体外诊断",   "体外诊断医疗器械 校准品/质控品溯源性"),
    ("18268",  "电磁兼容",   "测量、控制和实验室用电气设备 电磁兼容"),
    ("42125",  "电气安全",   "测量、控制和实验室用电气设备 安全"),
    ("10610",  "表面结构",   "产品几何技术规范 表面结构 轮廓法"),
    ("230.1",  "材料力学",   "金属材料 洛氏硬度试验"),
]


class Blocked(Exception):
    ""







def fetch_json(url, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=HDR)
            return json.loads(urllib.request.urlopen(req, timeout=40).read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 403:
                raise Blocked("列表接口返回 403")
            last = e
        except Exception as e:          
            last = e
        time.sleep(2 * (i + 1))
    raise last


def strip_sac(s):
    ""
    return re.sub(r"<[^>]+>", "", s or "").strip()


def seg_regex(num):
    ""



    return re.compile(r"^GB(/T)?\s*" + re.escape(num) + r"(\.\d+)?\s*-")


def search(num):
    url = (API + "?searchText=" + urllib.parse.quote(num)
           + "&pageNumber=1&pageSize=200&sortOrder=asc&sortField=standardNo")
    d = fetch_json(url)
    rows = d.get("rows") or []
    total = d.get("total")
    if total is None:
        raise RuntimeError('支撑列表缺少声明总数，不能确认完整性')
    total = int(total)
    page = 2
    while len(rows) < total:
        time.sleep(1.2)
        more = fetch_json(url.replace('pageNumber=1&', f'pageNumber={page}&'))
        batch = more.get('rows') or []
        if not batch or int(more.get('total', -1)) != total:
            raise RuntimeError(f'支撑列表未抓全或总数变化：{len(rows)}/{total}')
        rows.extend(batch)
        page += 1
    if len(rows) != total:
        raise RuntimeError(f'支撑列表数量不符：{len(rows)}/{total}')
    ids = [r.get('id') for r in rows]
    if len(ids) != len(set(ids)):
        raise RuntimeError('支撑列表翻页重复，停止更新')
    return rows, total


def detail_of(sid, tries=3):
    ""

    out = {"adopt": "", "ics": "", "ccs": "", "tc": "", "_ok": False}
    h = None
    for i in range(tries):
        try:
            req = urllib.request.Request(DETAIL + sid, headers={"User-Agent": HDR["User-Agent"]})
            h = urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "ignore")
            if len(h) > 2000:
                out["_ok"] = True
                break
        except urllib.error.HTTPError as e:
            if e.code == 403:
                raise Blocked("详情页返回 403")
            time.sleep(1.5 * (i + 1))
        except Exception:
            time.sleep(1.5 * (i + 1))
    if not h:
        return out
    txt = re.sub(r"<[^>]+>", " ", h)
    txt = re.sub(r"\s+", " ", txt)
    m = re.search(r"采标情况\s*(.*?)\s*(?:起草单位|相近标准)", txt)
    if m:
        out["adopt"] = m.group(1).strip()[:200]
    m = re.search(r"中国标准分类号\s*([A-Z]\d{1,3})", txt)
    if m:
        out["ccs"] = m.group(1)
    
    m = re.search(r"国际标准分类号\s*(.{0,200}?)(?:归口单位|$)", txt)
    if m:
        nums = re.findall(r"\b\d{2,3}(?:\.\d{1,3}){0,3}\b", m.group(1))
        out["ics"] = nums[-1] if nums else ""
    m = re.search(r"归口单位\s*(.{0,80}?)(?:主管部门|$)", txt)
    if m:
        out["tc"] = m.group(1).strip()
    return out


def load_cite_counts():
    ""


    p = os.path.join(DATA, "cite_counts.json")
    if not os.path.exists(p):
        return {}
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def cited_for(cites, code, num):
    ""
    codes = cites.get("codes") or {}
    segs = cites.get("segments") or {}
    key = re.sub(r"-\s*\d{4}\s*$", "", strip_sac(code)).strip()
    for cand in (key, key.replace("GB/T", "GB"), key.replace("GB/T", "GB/Z")):
        if cand in codes:
            return int(codes[cand])
    return int(segs.get(num.split(".")[0], 0) or 0)


def existing_codes():
    ""
    s = set()
    for fn in ("catalog.json", "history.json", "drafts.json"):
        p = os.path.join(DATA, fn)
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8") as f:
            for r in json.load(f):
                c = strip_sac(r.get("code", ""))
                if c:
                    s.add(re.sub(r"[\s—–-]", "", c.upper()))
    return s


def norm_key(code):
    return re.sub(r"[\s—–-]", "", strip_sac(code).upper())


def main():
    cites = load_cite_counts()
    have = existing_codes()
    print(f"现有库标准号 {len(have)} 个")

    picked = {}
    for num, tag, why in SEGMENTS:
        rx = seg_regex(num)
        rows, total = search(num)
        hit = [r for r in rows if rx.match(strip_sac(r.get("C_STD_CODE", "")))]
        live = [r for r in hit if (r.get("STATE") or "") in ("现行", "即将实施")]
        new = [r for r in live if norm_key(r.get("C_STD_CODE")) not in have]
        seg_cited = int((cites.get("segments") or {}).get(num.split(".")[0], 0) or 0)
        print(f"  {num:>7}  平台报 {str(total):>4} / 正则筛 {len(hit):>3} / 现行 {len(live):>3} "
              f"/ 新增 {len(new):>3} / 草案引用该系列 {seg_cited:>3} 份  {tag}")
        for r in live:
            code = strip_sac(r.get("C_STD_CODE"))
            k = norm_key(code)
            rec = {
                "code": code,
                "name": (r.get("C_C_NAME") or "").strip(),
                "status": r.get("STATE") or "现行",
                "issue": r.get("ISSUE_DATE") or "",
                "act": r.get("ACT_DATE") or "",
                "url": DETAIL + r.get("id", ""),
                "market": "NMPA",
                "tier": "支撑",          
                                        
                "seg": num,
                "topic": tag,
                "why": why,
                "cited": cited_for(cites, code, num),
                "already": k in have,
            }
            if k not in picked:            
                picked[k] = rec
        time.sleep(1.2)                    

    
    
    
    
    
    
    
    
    def _line_year(code):
        c = strip_sac(code).upper().replace("—", "-")
        m = re.match(r"^(GB/T|GB)\s*([\d.]+)", c)
        y = re.search(r"-(\d{4})$", c)
        return (m.group(1), m.group(2)) if m else None, int(y.group(1)) if y else 0

    
    best = {}
    for k, r in picked.items():
        ln, y = _line_year(r["code"])
        if not ln:
            continue
        grp = (ln, r.get("status") or "")
        if grp not in best or y > best[grp][1]:
            best[grp] = (k, y)
    dropped = []
    for k in list(picked):
        ln, _ = _line_year(picked[k]["code"])
        if not ln:
            continue
        grp = (ln, picked[k].get("status") or "")
        if best[grp][0] != k:
            dropped.append(picked.pop(k))
    if dropped:
        print(f"\n同一标准号、同一状态里有更新版本，旧版不入表（{len(dropped)} 条）："
              + "、".join(sorted(r["code"] for r in dropped)))

    new_rows = [r for r in picked.values() if not r["already"]]
    print(f"\n合计：候选 {len(picked)} 条，其中库里已有 {len(picked) - len(new_rows)} 条，"
          f"本次新增 {len(new_rows)} 条")
    
    print("抓详情页（拿采标情况 / ICS / 归口）…")
    for i, r in enumerate(new_rows, 1):
        sid = r["url"].rsplit("=", 1)[-1]
        r.update(detail_of(sid))
        r["adopt_ok"] = 1 if r.pop("_ok", False) else 0   
        if i % 10 == 0 or i == len(new_rows):
            print(f"  {i}/{len(new_rows)}")
        time.sleep(1.2)                    
    bad = [r["code"] for r in new_rows if not r["adopt_ok"]]
    if bad:
        print(f"  ⚠ 详情页没抓到 {len(bad)} 条（采标未知，按「不保证能在线看」处理）："
              + "、".join(bad))

    
    out = os.path.join(DATA, 'support.json')
    old = {}
    if os.path.exists(out):
        with open(out, encoding='utf-8') as f:
            old = {norm_key(r['code']): r for r in json.load(f)}
    for row in new_rows:
        before = old.get(norm_key(row['code']), {})
        if before.get('url') == row.get('url'):
            for k, v in before.items():
                if not row.get(k) and v:
                    row[k] = v
    if not new_rows:
        raise RuntimeError('通用支撑抓取为空，不写入')
    
    with open(out, "w", encoding="utf-8") as f:
        json.dump(new_rows, f, ensure_ascii=False, indent=1)
    print(f"\n已写 {out}（{len(new_rows)} 条）")
    st = {}
    for r in new_rows:
        st[r["status"]] = st.get(r["status"], 0) + 1
    print("  " + " / ".join(f"{k} {v}" for k, v in st.items()))
    noadopt = sum(1 for r in new_rows if not (r.get("adopt") or "").strip())
    print(f"  无采标（可在国家标准全文公开系统在线看）{noadopt} 条 / "
          f"有采标（官方不提供在线阅读）{len(new_rows) - noadopt} 条")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Blocked as e:
        print(f"\n⛔ {e}：本机 IP 被全国标准信息公共服务平台临时封禁。")
        print("   不是脚本写错了，是请求太密。平台原话：封禁到期后将自动恢复，请勿频繁重试。")
        print("   等 15~30 分钟后直接重跑本脚本即可（会重新生成 data/support.json）。")
        sys.exit(2)
