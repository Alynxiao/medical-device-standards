
""








import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
NEED = (3, 8)

for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8")
    except Exception:  
        pass


def call(script, args):
    path = os.path.join(HERE, script)
    if not os.path.exists(path):
        print(f"缺少脚本：{path}")
        return 1
    print(f"\n=== {script} {' '.join(args)} ===", flush=True)
    return subprocess.run([PY, path] + args, cwd=HERE).returncode


def main():
    if sys.version_info < NEED:
        print(f"需要 Python {NEED[0]}.{NEED[1]} 或更高，当前 {sys.version.split()[0]}")
        return 1

    ap = argparse.ArgumentParser(description="中国医械标准库")
    ap.add_argument("--build", action="store_true", help="只重新生成页面，不抓数据")
    ap.add_argument("--only", choices=["catalog", "history", "drafts", "detail", "support"], help="只抓某一个源")
    ap.add_argument("--market", choices=["all", "nmpa", "fda"], default="all", help="默认更新两个已接入市场")
    ap.add_argument("--open", action="store_true", help="生成后自动打开页面")
    a = ap.parse_args()

    args = ['--market', a.market]
    if a.build:
        args.append('--build')
    if a.only:
        args.extend(['--only', a.only])
    if a.open:
        args.append('--open')
    return call('scripts/safe_update.py', args)


if __name__ == "__main__":
    sys.exit(main())
