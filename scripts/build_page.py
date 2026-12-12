
""








import argparse
import datetime
import json
import os
import re
import sys
import webbrowser
from collections import defaultdict

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from stable_data import data_dir
DATA = data_dir()
TPL = os.path.join(HERE, "templates", "page.html")
BASE_NAME = "医械标准库"

VERSION = "1.1.0"


def qr_data_uri():
    ""

    import base64
    p = os.path.join(HERE, "assets", "qrcode.jpg")
    if not os.path.exists(p):
        return ""
    return "data:image/jpeg;base64," + base64.b64encode(open(p, "rb").read()).decode()









UNI = "__uni__"
NONE = "__none__"
NMPA_ORDER = [
    "01 有源手术器械", "02 无源手术器械", "03 神经和心血管手术器械", "04 骨科手术器械",
    "05 放射治疗器械", "06 医用成像器械", "07 医用诊察和监护器械", "08 呼吸、麻醉和急救器械",
    "09 物理治疗器械", "10 输血、透析和体外循环器械", "11 医疗器械消毒灭菌器械",
    "12 有源植入器械", "13 无源植入器械", "14 注输、护理和防护器械", "15 患者承载器械",
    "16 眼科器械", "17 口腔科器械", "18 妇产科、辅助生殖和避孕器械", "19 医用康复器械",
    "20 中医器械", "21 医用软件", "22 临床检验器械",
]
CAT_TO_NMPA = {
    
    "医疗器械生物学评价": UNI, "消毒灭菌通用技术": UNI, "医疗器械包装": UNI,
    "医用电气设备通用要求": UNI, "医疗器械质量管理": UNI,
    "医疗器械唯一标识（UDI）": UNI, "医疗器械临床评价": UNI,
    "医疗装备产业与应用": UNI, "可靠性与维修性技术": UNI, "纳米材料生物学评价": UNI,
    
    "医学实验室与体外诊断器械和试剂": "22 临床检验器械",
    "外科植入物": "13 无源植入器械",
    "医用增材制造技术医疗器械": "13 无源植入器械",   
    "口腔材料、器械和设备": "17 口腔科器械",
    "医用X射线设备及用具": "06 医用成像器械",
    "医用超声设备": "06 医用成像器械",
    "医用光学和仪器": "06 医用成像器械",             
    "输液、输血、采血、引流器械": "14 注输、护理和防护器械",
    "医用防护器械": "14 注输、护理和防护器械",
    "注射器（针）、穿刺器械": "14 注输、护理和防护器械",
    "放射治疗、核医学和放射剂量学": "05 放射治疗器械",
    "呼吸麻醉设备及装置": "08 呼吸、麻醉和急救器械",
    "除颤器、起搏器": "08 呼吸、麻醉和急救器械",     
    "外科手术器械": "02 无源手术器械",
    "医用体外循环设备及装置": "10 输血、透析和体外循环器械",
    "物理治疗器械": "09 物理治疗器械",
    "避孕与妇产科器械": "18 妇产科、辅助生殖和避孕器械",
    "辅助生殖医疗器械": "18 妇产科、辅助生殖和避孕器械",
    "消毒灭菌设备": "11 医疗器械消毒灭菌器械",
    "医用血管内导管及非血管内导管": "03 神经和心血管手术器械",
    "手术、治疗电子仪器": "01 有源手术器械",
    "医用机器人": "01 有源手术器械",
    "诊断电子仪器": "07 医用诊察和监护器械",
    "监护电子仪器": "07 医用诊察和监护器械",
    "生物电信号反馈设备": "07 医用诊察和监护器械",
    "脑机接口医疗器械": "07 医用诊察和监护器械",
    "婴儿保育设备": "07 医用诊察和监护器械",
    "听诊器": "07 医用诊察和监护器械",
    "中医器械": "20 中医器械",
    "人工智能医疗器械": "21 医用软件",
    "患者承载器械": "15 患者承载器械",
    "医用康复器械": "19 医用康复器械",
    "其他": NONE,
}







NAME_SPLIT = [
    
    ("04 骨科手术器械",
     ["骨科", "骨钻", "骨锯", "骨钳", "骨剪", "骨凿", "骨锉", "骨锤",
      "咬骨", "骨刀", "植骨", "颅骨钻", "骨牵引", "复位钳", "打拔器"],
     ["牙", "植入物", "植入器械", "接骨板", "螺钉", "髓内钉", "骨水泥", "环抱器"]),
    ("16 眼科器械",
     ["眼科", "检眼镜", "验光", "裂隙灯", "眼压计", "视力表", "角膜",
      "眼底", "眼轴", "人工晶状体", "人工晶体", "白内障", "视野计", "同视机"],
     ["内窥镜", "手术显微镜"]),
    
    ("12 有源植入器械",
     ["起搏器", "人工耳蜗", "植入式神经刺激", "神经刺激器",
      "植入式心脏", "植入式心律", "脑深部刺激", "有源植入"],
     ["植入式给药"]),
]


def load(name):
    p = os.path.join(DATA, name)
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def load_fda():
    ""



















    p = os.path.join(DATA, "fda_rows.json")
    if not os.path.exists(p):
        return []
    from stable_data import enrich
    with open(p, encoding="utf-8") as f:
        return enrich(json.load(f))


def norm_family(code):
    ""


    c = (code or "").upper().replace("—", "-").replace("–", "-").strip()
    m = re.match(r"^(YY/T|YY/Z|YY|GB/T|GB/Z|GB)\s*([\d.]+)", c)
    if not m:
        return None
    fam = "YY" if m.group(1).startswith("YY") else "GB"
    num = ".".join(str(int(x)) if x.isdigit() else x for x in m.group(2).split("."))
    return (fam, num)


def std_type(code):
    c = (code or "").upper()
    if c.startswith("GB"):
        return "国标"
    if c.startswith("YY"):
        return "行标"
    return "其他"


def nature(code):
    c = (code or "").upper().replace(" ", "")
    if c.startswith("GB/Z") or c.startswith("YY/Z"):
        return "指导性"
    if c.startswith("YY/T") or c.startswith("GB/T"):
        return "推荐性"
    if c.startswith("YY") or c.startswith("GB"):
        return "强制性"
    return ""


def _year(code):
    ""
    m = re.search(r"-\s*(\d{4})\s*$", (code or "").replace("—", "-").replace("–", "-"))
    return int(m.group(1)) if m else 0


def norm_name(s):
    s = (s or "").replace("—", "-").replace("–", "-")
    s = re.sub(r"[（(].*?[）)]", "", s)
    s = re.sub(r"\s+", "", s)
    return s.strip()


def strip_part(s):
    ""

    return re.sub(r"第\s*[0-9一二三四五六七八九十]+\s*部分[:：]?", "", s)


def today():
    return datetime.date.today().isoformat()











METH_W = ["试验方法", "测试方法", "检验方法", "检测方法", "测定方法", "评价方法", "分析方法",
          "表征方法", "试验规程", "标准方法", "测量程序", "的测定", "测定法",
          "试验", "测试", "测定", "分析", "测量", "表征", "评估", "评价"]

METH_END = ("方法", "试验", "程序", "规程", "法", "测定", "测试", "分析", "评价", "评估", "表征", "测量")
METH_NO = ["要求", "规范", "术语"]   


METH_PHRASE = ["试验方法", "测试方法", "检验方法", "检测方法", "测定方法", "评价方法",
               "分析方法", "表征方法", "试验规程", "测量程序"]
PROD_W = ["假体", "手术器械", "设备", "器具", "系统", "装置", "导管", "导丝", "支架", "球囊", "封堵",
          "敷料", "缝线", "缝合线", "注射器", "注射针", "输液器", "输血器", "针", "机", "仪", "盒",
          "包", "钳", "剪", "刀", "镊", "钩", "钻", "锯", "床", "套", "插头", "接头", "阀", "泵",
          "罐", "袋", "种植体", "瓣膜", "起搏器", "除颤", "吻合器", "内窥镜", "喉镜", "避孕套",
          "节育器", "听诊器", "体温计",
          
          
          "刃具", "水门汀", "胶囊", "分离器", "封闭", "粘接", "海绵", "管路", "牙冠", "贴面",
          "衬垫", "义齿", "充填", "印模"]
MAT_W = ["材料", "专用料", "加工材", "粉料", "棒材", "板材", "管材", "粉末", "绳材", "丝材", "型材",
         "聚合物", "树脂", "合金", "陶瓷", "玻璃", "不锈钢", "纯钛", "钛合金", "镍钛", "镍-钛",
         "钛-6铝", "钴铬", "钴-铬", "钽", "镁", "锌", "聚乙烯", "聚丙烯", "聚四氟乙烯", "聚醚醚酮",
         "聚乳酸", "聚丙交酯", "聚氨酯", "聚碳酸酯", "聚氯乙烯", "聚烯烃", "硅橡胶", "硅胶", "硅凝胶",
         "胶原", "明胶", "壳聚糖", "纤维素", "水凝胶", "海藻酸", "透明质酸", "羟基磷灰石", "氧化铝",
         "氧化锆", "磷酸钙", "脱细胞", "丝素", "非织造布"]


MAT_GROUPS = [
    ("金属材料", ["不锈钢", "纯钛", "钛合金", "镍钛", "镍-钛", "钛-6铝", "钴铬", "钴-铬", "钽",
                  "镁", "锌", "合金"]),
    ("高分子材料", ["聚乙烯", "聚丙烯", "聚四氟乙烯", "聚醚醚酮", "聚乳酸", "聚丙交酯", "聚氨酯",
                    "聚碳酸酯", "聚氯乙烯", "聚烯烃", "硅橡胶", "硅胶", "硅凝胶", "树脂", "聚合物",
                    "水凝胶", "海藻酸", "透明质酸", "非织造布"]),
    ("陶瓷与无机材料", ["陶瓷", "氧化铝", "氧化锆", "羟基磷灰石", "磷酸钙", "生物玻璃", "玻璃"]),
    ("天然与生物源材料", ["胶原", "明胶", "壳聚糖", "纤维素", "脱细胞", "动物源", "异种", "丝素",
                          "牛", "猪"]),
    ("其他材料", []),
]


def role_of(name):
    ""












    n = (name or "").strip()
    if any(w in n for w in METH_NO):
        pass
    elif any(w in n for w in METH_PHRASE):
        return "方法"
    elif n.endswith(METH_END):
        return "方法"
    elif any(w in n for w in METH_W) and not any(w in n for w in PROD_W) \
            and not any(w in n for w in ["试剂", "校准品", "质控品", "参考品", "软件"]):
        return "方法"
    if not any(w in n for w in PROD_W) and any(w in n for w in MAT_W):
        return "材料"
    return "要求"


def mat_group_of(name):
    n = name or ""
    for g, ws in MAT_GROUPS:
        if any(w in n for w in ws):
            return g
    return "其他材料"


def attach_detail(rows):
    ""
    path = os.path.join(DATA, "catalog_detail.json")
    det = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
        
        det = {(k or "").strip(): v for k, v in raw.items()
               if isinstance(v, dict) and "error" not in v}
    miss = 0
    for r in rows:
        d = det.get((r["code"] or "").strip(), {})
        if d:
            r["ics"] = d.get("ics", "")
            r["ccs"] = d.get("ccs", "")
            r["tc"] = d.get("tc", "")
            r["adopt"] = d.get("adopt", "")
            r["scope"] = d.get("scope", "")
        else:
            miss += 1
            
            if r.get("src") != "support":
                r["ics"] = r["ccs"] = r["tc"] = r["adopt"] = r["scope"] = ""
        r["role"] = role_of(r["name"])
        r["mat"] = mat_group_of(r["name"]) if r["role"] == "材料" else ""
    if miss:
        print(f"  提示：{miss} 条没有详情字段（草案/备案库来源），按用途和材料种类仍按名称判")
    return det


def build_rows():
    cat = load("catalog.json")
    his = load("history.json")
    dra = load("drafts.json")
    T = today()

    rows = []
    seen = set()

    def _code_key(code):
        c = (code or "").upper().replace("—", "-").replace("–", "-")
        return re.sub(r"\s+", "", c)

    def add(r):
        
        
        
        
        f = norm_family(r["code"])
        if f:
            k = (f[0], f[1], _year(r["code"]))
        else:
            
            
            k = ("_", _code_key(r["code"]), norm_name(r.get("name", "")))
        if k in seen:
            return
        seen.add(k)
        r["type"] = std_type(r["code"])
        r["nature"] = nature(r["code"])
        r.setdefault("tier", "专用")       
        r.setdefault("market", "NMPA")     
        fam = norm_family(r["code"])
        r["grp"] = (fam[0] + " " + fam[1]) if fam else ""
        rows.append(r)

    
    for r in cat:
        add({
            "code": r["code"], "name": r["name"], "status": r.get("status") or "现行",
            "issue": r.get("issue", ""), "act": r.get("act", ""),
            "area": r.get("area", ""), "cat1": r.get("cat1", ""), "cat2": r.get("cat2", ""),
            "amend": r.get("amend", ""), "note": r.get("amend") if r.get("amend") not in ("/", "", None) else "",
            "url": r.get("url", ""), "src": "catalog",
        })

    
    
    
    known = defaultdict(int)          
    for r in rows:
        f = norm_family(r["code"])
        if f:
            known[f] = max(known[f], _year(r["code"]))
    for r in his:
        f = norm_family(r["code"])
        if f:
            known[f] = max(known[f], _year(r["code"]))

    for r in his:
        f = norm_family(r["code"])
        y = _year(r["code"])
        superseded = bool(f) and known.get(f, 0) > y
        if r.get("status") == "废止" or superseded:
            
            
            continue
        st = "即将实施" if (r.get("act") or "") > T else "现行"
        add({
            "code": r["code"], "name": r["name"], "status": st,
            "issue": r.get("issue", ""), "act": r.get("act", ""),
            "area": "", "cat1": "", "cat2": "", "amend": "", "note": "",
            "url": r.get("url", ""), "src": "history",
        })

    
    
    pub_year = {}
    name2pos = {}
    for r in rows:
        if r["status"] in ("现行", "即将实施"):
            y = (r.get("issue") or "")[:4]
            nm = norm_name(r["name"])
            if nm and y.isdigit():
                pub_year[nm] = max(pub_year.get(nm, 0), int(y))
        if r["cat1"]:
            name2pos.setdefault(norm_name(r["name"]), (r["area"], r["cat1"], r["cat2"]))

    for r in dra:
        nm = norm_name(r["name"])
        dy = (r.get("issue") or "")[:4]
        promoted = bool(nm) and nm in pub_year and dy.isdigit() and pub_year[nm] >= int(dy)
        
        
        pos = name2pos.get(nm) or name2pos.get(strip_part(nm))
        add({
            "code": r.get("code", ""), "name": r["name"], "status": "征求意见中",
            "issue": r.get("issue", ""), "act": "", "deadline": r.get("deadline", ""),
            "area": pos[0] if pos else "", "cat1": pos[1] if pos else "", "cat2": pos[2] if pos else "",
            "amend": "",
            "note": "同名标准已发布" if promoted else "",
            "url": r.get("url", ""), "src": "draft",
        })

    
    
    
    
    sup = load("support.json")
    for r in sup:
        add({
            "code": r["code"], "name": r["name"], "status": r.get("status") or "现行",
            "issue": r.get("issue", ""), "act": r.get("act", ""),
            "area": "", "cat1": "", "cat2": "", "amend": "", "note": "",
            "url": r.get("url", ""), "src": "support",
            "tier": "支撑", "market": r.get("market") or "NMPA",
            "topic": r.get("topic", ""), "why": r.get("why", ""),
            "cited": r.get("cited", 0),
            
            "adopt_ok": r.get("adopt_ok", 1),
            "ics": r.get("ics", ""), "ccs": r.get("ccs", ""),
            "tc": r.get("tc", ""), "adopt": r.get("adopt", ""), "scope": "",
        })

    
    
    
    grp_cat = {}
    for r in rows:
        if r["cat1"] and r["grp"]:
            grp_cat.setdefault(r["grp"], (r["area"], r["cat1"], r["cat2"]))
    for r in rows:
        if not r["cat1"] and r["grp"] in grp_cat:
            r["area"], r["cat1"], r["cat2"] = grp_cat[r["grp"]]
    for r in rows:
        r["nmpa"] = CAT_TO_NMPA.get(r["cat1"], NONE) if r["cat1"] else NONE
        nm = r["name"] or ""
        for cls, words, skip in NAME_SPLIT:
            if any(w in nm for w in skip):
                continue
            if any(w in nm for w in words):
                r["nmpa"] = cls
                break

    
    cnt = defaultdict(int)
    for r in rows:
        if r["grp"]:
            cnt[r["grp"]] += 1
    for r in rows:
        r["vers"] = cnt.get(r["grp"], 1) if r["grp"] else 1

    def _sort_key(code):
        ""
        c = (code or "").upper().replace("—", "-").replace("–", "-")
        m = re.match(r"^(YY/T|YY/Z|YY|GB/T|GB/Z|GB)\s*([\d.]+)", c)
        if not m:
            return (9, (), 0)
        fam = 0 if m.group(1).startswith("YY") else 1
        nums = tuple(int(x) for x in m.group(2).split(".") if x.isdigit())
        return (fam, nums, 0)

    
    
    
    ORDER = {"现行": 0, "即将实施": 1, "征求意见中": 2}

    def _pub_key(r):
        d = re.sub(r"\D", "", (r.get("issue") or ""))[:8]
        return -int(d) if d else 0

    rows.sort(key=lambda r: (ORDER.get(r["status"], 9), _pub_key(r), _sort_key(r["code"])))
    attach_detail(rows)   
    return rows


def main():
    ap = argparse.ArgumentParser(description="医械标准库 · 生成离线页面")
    ap.add_argument("--open", action="store_true", help="生成后打开")
    a = ap.parse_args()

    rows = build_rows()
    if not rows:
        print("data/ 下没有数据，先跑 python scripts/fetch_all.py")
        return 1

    
    
    fda = load_fda()
    if fda:
        from stable_data import validate_fda
        baseline = os.path.join(HERE, 'references', 'fda_enrichment.json')
        with open(baseline, encoding='utf-8') as f:
            validate_fda(fda, json.load(f))
    allrows = rows + fda

    dates = [r["issue"] for r in rows if r.get("issue")]
    fdates = [r["d"] for r in fda if r.get("d")]
    updated = max(dates + fdates) if (dates or fdates) else today()
    upd_nmpa = max(dates) if dates else ""
    upd_fda = max(fdates) if fdates else ""

    stats = {
        
        
        "all": len(rows),
        "total": len(allrows),
        "现行": sum(1 for r in rows if r["status"] == "现行"),
        "即将实施": sum(1 for r in rows if r["status"] == "即将实施"),
        "征求意见中": sum(1 for r in rows if r["status"] == "征求意见中"),
        
        
        "专用": sum(1 for r in rows if r.get("tier") != "支撑"),
        "支撑": sum(1 for r in rows if r.get("tier") == "支撑"),
        "nmpa": len(rows),
        "fda": len(fda),
        "ce": 0,
    }

    
    
    zh2en = {}
    zp = os.path.join(DATA, "zh2en.json")
    if os.path.exists(zp):
        with open(zp, encoding="utf-8") as f:
            zh2en = json.load(f)

    with open(TPL, encoding="utf-8") as f:
        tpl = f.read()
    html = (tpl
            .replace("__TITLE__", BASE_NAME)
            .replace("__VERSION__", VERSION)
            .replace("__QRCODE__", qr_data_uri())
            .replace("__UPDATED__", updated)
            .replace("__UPDATED_NMPA__", upd_nmpa)
            .replace("__UPDATED_FDA__", upd_fda)
            .replace("__STATS__", json.dumps(stats, ensure_ascii=False))
            .replace("__ZH2EN__", json.dumps(zh2en, ensure_ascii=False))
            .replace("__DATA__", json.dumps(allrows, ensure_ascii=False, separators=(",", ":"))))

    out = os.path.join(HERE, f"{BASE_NAME}_{updated}.html")
    
    
    
    
    if os.path.exists(out):
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        out = os.path.join(HERE, f"{BASE_NAME}_{updated}_{ts}.html")
        print(f"注意：{BASE_NAME}_{updated}.html 已存在，本次另存为 {os.path.basename(out)}（不覆盖原件）")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"已生成 {out}（{len(allrows)} 条，{os.path.getsize(out)//1024} KB）")
    print(f"  市场：NMPA {len(rows)} / FDA {len(fda)} / CE 0")
    print("  现行 {现行} / 即将实施 {即将实施} / 征求意见中 {征求意见中}".format(**stats))
    print("  范围：医械专用 {专用} / 通用支撑 {支撑}".format(**stats))
    rc = defaultdict(int)
    for r in rows:
        rc[r.get("role") or "要求"] += 1
    print("  按用途：产品要求 {} / 材料 {} / 试验方法 {}".format(
        rc.get("要求", 0), rc.get("材料", 0), rc.get("方法", 0)))
    mc = defaultdict(int)
    for r in rows:
        if r.get("mat"):
            mc[r["mat"]] += 1
    print("  材料种类：" + " / ".join(f"{g} {mc.get(g,0)}" for g, _ in MAT_GROUPS))
    if a.open:
        webbrowser.open(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
