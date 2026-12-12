
""








import json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, urlopen

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from stable_data import data_dir
DATA = data_dir()
BASE = "https://app.nidc.org.cn/biaogzx/"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"


RE_FILE = re.compile(r'<a[^>]+href="([^"]*openFileById[^"]*)"[^>]*>(.*?)</a>', re.S | re.I)


def fetch(url, tries=3):
    for k in range(tries):
        try:
            req = Request(url, headers={"User-Agent": UA, "Referer": BASE})
            with urlopen(req, timeout=25) as r:
                raw = r.read()
            
            try:
                return raw.decode("gb18030")
            except UnicodeDecodeError:
                return raw.decode("utf-8", "ignore")
        except Exception:
            if k == tries - 1:
                return ""
            time.sleep(1.2 * (k + 1))
    return ""


def one(item):
    html = fetch(item["url"])
    out = {"code": item.get("code", ""), "name": item.get("name", ""),
           "page": item["url"], "pdf": "", "doc": "", "ok": False}
    if not html:
        return out
    files = []
    for href, txt in RE_FILE.findall(html):
        t = re.sub(r"<[^>]+>", "", txt).strip()
        full = href if href.startswith("http") else BASE + href.lstrip("./")
        files.append((full, t))
    
    
    if files:
        out["pdf"] = files[0][0]
    if len(files) > 1:
        out["doc"] = files[1][0]
    for full, t in files:
        if "说明" in t:                      
            out["doc"] = full
            if out["pdf"] == full and len(files) > 1:
                out["pdf"] = [f for f, _ in files if f != full][0]
    out["ok"] = bool(out["pdf"])
    return out


def main():
    drafts = json.load(open(os.path.join(DATA, "drafts.json"), encoding="utf-8"))
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    if limit:
        drafts = drafts[:limit]
    print(f"待抓 {len(drafts)} 条")
    done, ok = 0, 0
    res = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        for r in ex.map(one, drafts):
            res.append(r)
            done += 1
            ok += r["ok"]
            if done % 50 == 0:
                print(f"  {done}/{len(drafts)}  命中 {ok}")
    json.dump(res, open(os.path.join(DATA, "draft_files.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"完成 {done} 条，拿到 PDF {ok} 条，未拿到 {done-ok} 条")


if __name__ == "__main__":
    main()
