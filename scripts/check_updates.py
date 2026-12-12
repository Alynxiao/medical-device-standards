
""




















import argparse
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from stable_data import data_dir
DATA = data_dir()

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"


def _open(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _text(raw):
    for enc in ("utf-8", "gbk", "gb18030"):
        try:
            return raw.decode(enc)
        except Exception:  
            continue
    return raw.decode("utf-8", "ignore")


def check_nmpa(auto_full=True):
    ""






    print("[NMPA] 快速核对时效（不全量抓取）")
    
    
    catalog_file = os.path.join(DATA, "catalog.json")
    local_latest = None
    has_local_data = False
    old_catalog = []
    old_drafts = []
    
    if os.path.exists(catalog_file):
        try:
            with open(catalog_file, "r", encoding="utf-8") as f:
                old_catalog = json.load(f)
            issues = [r.get("issue") for r in old_catalog if r.get("issue")]
            local_latest = max(issues) if issues else None
            has_local_data = len(old_catalog) > 0
            print(f"  本地库最新发布日：{local_latest or '(无数据)'}")
        except Exception as e:  
            print(f"  读本地库失败：{e}")
    else:
        print("  本地库不存在")
    
    
    drafts_file = os.path.join(DATA, "drafts.json")
    if os.path.exists(drafts_file):
        try:
            with open(drafts_file, "r", encoding="utf-8") as f:
                old_drafts = json.load(f)
        except Exception:  
            pass
    
    
    if not has_local_data:
        if auto_full:
            print("  → 本地无数据，自动触发全量抓取...")
            return _run_nmpa_full_and_diff(old_catalog, old_drafts, reason="从无到有")
        else:
            return True, "本地库为空，需要全量抓取", True
    
    
    try:
        url = "https://app.nidc.org.cn/biaogzx/dataGkZqyj.do?formAction=listHbbp&type=bzca&index=1&pageSize=100"
        raw = _open(url, timeout=30)
        text = _text(raw)
        
        
        dates = re.findall(r'<td[^>]*>(\d{4}-\d{2}-\d{2})</td>', text)
        draft_latest = max(dates) if dates else None
        print(f"  草案通知最新日期：{draft_latest or '(解析失败)'}")
    except Exception as e:  
        print(f"  抓草案通知失败：{e}")
        draft_latest = None
    
    
    has_update = False
    msg_parts = []
    
    if local_latest and draft_latest:
        if draft_latest > local_latest:
            msg_parts.append(f"草案通知有新批次（本地库 {local_latest} vs 草案 {draft_latest}）")
            has_update = True
            
            
            if auto_full:
                print("  → 检测到更新，自动触发全量抓取...")
                return _run_nmpa_full_and_diff(old_catalog, old_drafts, reason="增量更新")
        else:
            msg_parts.append(f"草案通知无新批次（本地库已达 {local_latest}）")
    elif not draft_latest:
        msg_parts.append("草案通知抓取失败，无法判断")
    
    
    
    msg_parts.append("（注意：此检查只核对草案通知，不包括药监局新标准公告）")
    
    return has_update, "\n".join(msg_parts), False


def _run_nmpa_full_and_diff(old_catalog, old_drafts, reason="更新"):
    ""
    try:
        run_script = os.path.join(HERE, "run.py")
        result = subprocess.run(
            [sys.executable, run_script, "--market", "nmpa"],
            cwd=HERE,
            capture_output=True,
            text=True,
            timeout=1800,  
        )
        output = result.stdout + result.stderr
        
        lines = output.strip().split("\n")
        print("\n".join(lines[-20:]))
        
        if result.returncode != 0:
            return False, f"NMPA 全量抓取失败：退出码 {result.returncode}", True
        
        
        active_data = data_dir()
        catalog_file = os.path.join(active_data, "catalog.json")
        drafts_file = os.path.join(active_data, "drafts.json")
        new_catalog = []
        new_drafts = []
        
        if os.path.exists(catalog_file):
            with open(catalog_file, "r", encoding="utf-8") as f:
                new_catalog = json.load(f)
        if os.path.exists(drafts_file):
            with open(drafts_file, "r", encoding="utf-8") as f:
                new_drafts = json.load(f)
        
        
        old_codes = {r.get("code") for r in old_catalog if r.get("code")}
        new_codes = {r.get("code") for r in new_catalog if r.get("code")}
        added_codes = new_codes - old_codes
        
        old_draft_ids = {r.get("id") for r in old_drafts if r.get("id")}
        new_draft_ids = {r.get("id") for r in new_drafts if r.get("id")}
        added_drafts = new_draft_ids - old_draft_ids
        
        
        msg = f"NMPA {reason}完成：\n"
        msg += f"  现行标准：新增 {len(added_codes)} 条（总 {len(new_catalog)} 条）\n"
        msg += f"  征求意见稿：新增 {len(added_drafts)} 条（总 {len(new_drafts)} 条）"
        
        return True, msg, False
        
    except Exception as e:  
        return False, f"NMPA 全量抓取失败：{e}", True


def check_fda(auto_full=True):
    ""






    print("[FDA] 调用 fetch_fda.py --check")
    
    
    fda_file = os.path.join(DATA, "fda_rows.json")
    has_local_data = os.path.exists(fda_file)
    
    if not has_local_data:
        if auto_full:
            print("  → 本地无数据，自动触发全量抓取...")
            script = os.path.join(HERE, "scripts", "fetch_fda.py")
            try:
                result = subprocess.run(
                    [sys.executable, os.path.join(HERE, "run.py"), "--market", "fda"],
                    cwd=HERE,
                    capture_output=True,
                    text=True,
                    timeout=1200,
                )
                output = result.stdout + result.stderr
                print(output.strip())
                
                
                total_file = os.path.join(data_dir(), 'fda_rows.json')
                with open(total_file, encoding='utf-8') as f:
                    total = len(json.load(f))
                
                if result.returncode == 0:
                    return True, f"FDA 全量抓取完成（从无到有，共 {total} 条）", total
                else:
                    return False, f"FDA 全量抓取失败：退出码 {result.returncode}", 0
            except Exception as e:  
                return False, f"FDA 全量抓取失败：{e}", 0
        else:
            return True, "FDA 本地无数据，需要全量抓取", 0
    
    
    script = os.path.join(HERE, "scripts", "fetch_fda.py")
    try:
        result = subprocess.run(
            [sys.executable, script, "--check"],
            cwd=HERE,
            capture_output=True,
            text=True,
            timeout=1200,
        )
        output = result.stdout + result.stderr
        print(output.strip())
        
        
        match = re.search(r'新增\s*(\d+)\s*条', output)
        if result.returncode != 0:
            raise RuntimeError("FDA 检查未成功，不能报告无新增")
        new_count = int(match.group(1)) if match else 0
        has_update = new_count > 0
        
        msg = f"FDA 新增 {new_count} 条" if has_update else "FDA 无新增"
        return has_update, msg, new_count
    except Exception as e:  
        return False, f"FDA 检查失败：{e}", 0


def main():
    parser = argparse.ArgumentParser(description="医械标准增量更新检查")
    parser.add_argument(
        "--market",
        choices=["nmpa", "fda", "all"],
        default="nmpa",
        help="指定市场范围（默认：nmpa）",
    )
    args = parser.parse_args()
    
    has_update_overall = False
    messages = []
    
    
    if args.market in ("nmpa", "all"):
        has_nmpa, msg_nmpa, need_full = check_nmpa()
        messages.append(f"[NMPA]\n{msg_nmpa}")
        has_update_overall = has_update_overall or has_nmpa
        print()
    
    
    if args.market in ("fda", "all"):
        has_fda, msg_fda, new_fda = check_fda()
        messages.append(f"[FDA]\n{msg_fda}")
        has_update_overall = has_update_overall or has_fda
        print()
    
    
    print("=" * 60)
    print("汇总：")
    for msg in messages:
        print(msg)
    print()
    
    if any('失败' in msg or '无法判断' in msg for msg in messages):
        print('检查未完成，不得判为无新增。')
        return 2
    if has_update_overall:
        print("✓ 检测到更新，建议运行增量更新脚本")
        return 1  
    else:
        print("✓ 无新增更新")
        return 0  


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n用户中断")
        sys.exit(2)
    except Exception as e:  
        print(f"出错：{e}")
        sys.exit(2)
