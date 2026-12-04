#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ------------------------------------------------------------------
#  AIDriveLab · clear-agent-file
#  AI 工作垃圾清理 · 移进回收站脚本
#  Copyright (c) 2026 AIDriveLab（AI驱动创新）. All rights reserved.
# ------------------------------------------------------------------
"""把东西移进回收站（废纸篓），不永久删除。支持 Windows、macOS、Linux。

用法（Windows 把 python3 换成 python 或 py -3）：
  python3 trash.py --auto <scan.py 存的 JSON>          只清"直接清"那一类
  python3 trash.py --paths <路径1> <路径2> … [--within <放项目的文件夹>] --yes
                                                       清用户点了头的几项
  python3 trash.py --paths <文件夹> --older-than 30 --yes
                                                       只清 30 天以前改过的文件，文件夹留着
  加 --dry-run 只说会清哪些，不动手

规矩（写死在代码里）：
  "不能删"的一律不动，加 --yes 也不动。
  "要确认"和"认不出"的，不加 --yes 不动。--yes 只能在用户点头以后加。
  --auto 动手前把每一项重新量一次：24 小时内变过的跳过，不是"直接清"的跳过。
  --older-than 只清到期的文件，不动文件夹本身，也不碰没到期的文件。
  移不进回收站就停下报错，不改成永久删除。
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scan  # noqa: E402

PS = r"""
Add-Type -AssemblyName Microsoft.VisualBasic
$p = $env:ACF_TARGET
if (Test-Path -LiteralPath $p -PathType Container) {
  [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteDirectory($p, 'OnlyErrorDialogs', 'SendToRecycleBin')
} else {
  [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile($p, 'OnlyErrorDialogs', 'SendToRecycleBin')
}
"""

PS_MANY = r"""
Add-Type -AssemblyName Microsoft.VisualBasic
Get-Content -LiteralPath $env:ACF_LIST -Encoding UTF8 | ForEach-Object {
  $p = $_
  if ($p -and (Test-Path -LiteralPath $p)) {
    try {
      if (Test-Path -LiteralPath $p -PathType Container) {
        [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteDirectory($p, 'OnlyErrorDialogs', 'SendToRecycleBin')
      } else {
        [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile($p, 'OnlyErrorDialogs', 'SendToRecycleBin')
      }
    } catch { Write-Error $_ }
  }
}
"""

AS = 'on run argv\ntell application "Finder" to delete (POSIX file (item 1 of argv) as alias)\nend run'
AS_MANY = 'on run argv\nrepeat with p in argv\ntell application "Finder" to delete (POSIX file p as alias)\nend repeat\nend run'


def to_trash(p):
    """移进回收站。成功返回 None，失败返回原因。路径一律当参数或环境变量传，不拼进命令。"""
    try:
        if scan.IS_WIN:
            exe = shutil.which("powershell") or shutil.which("pwsh")
            if not exe:
                return "找不到 PowerShell"
            env = dict(os.environ, ACF_TARGET=p)
            r = subprocess.run([exe, "-NoProfile", "-NonInteractive", "-Command", PS],
                               env=env, capture_output=True, text=True)
        elif scan.IS_MAC:
            r = subprocess.run(["osascript", "-e", AS, p], capture_output=True, text=True)
        else:
            if shutil.which("gio"):
                r = subprocess.run(["gio", "trash", "--", p], capture_output=True, text=True)
            elif shutil.which("trash-put"):
                r = subprocess.run(["trash-put", "--", p], capture_output=True, text=True)
            else:
                return "这台电脑没有 gio 或 trash-put，移不进回收站"
    except OSError as e:
        return str(e)
    if r.returncode != 0:
        return (r.stderr or r.stdout or "返回码 %d" % r.returncode).strip()[:300]
    if os.path.lexists(p):
        return "命令跑完了，东西还在原处"
    return None


def _chunks(seq, n):
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def to_trash_many(paths):
    """一批一起移进回收站。返回 (已经移走的, [(路径, 原因)])。路径只通过参数或文件传，不拼进命令。"""
    ok, failed = [], []
    if not paths:
        return ok, failed

    def settle(chunk, err):
        for p in chunk:
            if os.path.lexists(p):
                failed.append((p, err or "命令跑完了，东西还在原处"))
            else:
                ok.append(p)

    try:
        if scan.IS_WIN:
            exe = shutil.which("powershell") or shutil.which("pwsh")
            if not exe:
                return [], [(p, "找不到 PowerShell") for p in paths]
            fd, listfile = tempfile.mkstemp(prefix="acf-", suffix=".txt")
            os.close(fd)
            try:
                with open(listfile, "w", encoding="utf-8-sig", newline="\n") as f:
                    f.write("\n".join(paths))
                env = dict(os.environ, ACF_LIST=listfile)
                r = subprocess.run([exe, "-NoProfile", "-NonInteractive", "-Command", PS_MANY],
                                   env=env, capture_output=True, text=True)
            finally:
                try:
                    os.remove(listfile)
                except OSError:
                    pass
            err = None if r.returncode == 0 else (r.stderr or r.stdout or "返回码 %d" % r.returncode).strip()[:300]
            settle(paths, err)
        elif scan.IS_MAC:
            for chunk in _chunks(paths, 100):
                r = subprocess.run(["osascript", "-e", AS_MANY] + chunk, capture_output=True, text=True)
                err = None if r.returncode == 0 else (r.stderr or r.stdout or "返回码 %d" % r.returncode).strip()[:300]
                settle(chunk, err)
        else:
            if shutil.which("gio"):
                tool = ["gio", "trash", "--"]
            elif shutil.which("trash-put"):
                tool = ["trash-put", "--"]
            else:
                return [], [(p, "这台电脑没有 gio 或 trash-put，移不进回收站") for p in paths]
            for chunk in _chunks(paths, 100):
                r = subprocess.run(tool + chunk, capture_output=True, text=True)
                err = None if r.returncode == 0 else (r.stderr or r.stdout or "返回码 %d" % r.returncode).strip()[:300]
                settle(chunk, err)
    except OSError as e:
        return ok, failed + [(p, str(e)) for p in paths if os.path.lexists(p)]
    return ok, failed


def older_files(p, days, now=None):
    """p 里修改时间早于 days 天前的文件，返回 [(路径, 大小)]。p 本身是文件也算。"""
    cut = (time.time() if now is None else now) - days * 86400
    out = []
    if os.path.isfile(p) and not os.path.islink(p):
        try:
            st = os.lstat(p)
        except OSError:
            return out
        if st.st_mtime < cut:
            size = getattr(st, "st_blocks", None)
            out.append((p, size * 512 if size is not None else st.st_size))
        return out
    stack = [p]
    while stack:
        d = stack.pop()
        try:
            it = os.scandir(d)
        except OSError:
            continue
        with it:
            for e in it:
                try:
                    if e.is_symlink():
                        continue
                    if e.is_dir(follow_symlinks=False):
                        stack.append(e.path)
                        continue
                    st = e.stat(follow_symlinks=False)
                except OSError:
                    continue
                if st.st_mtime < cut:
                    size = getattr(st, "st_blocks", None)
                    out.append((e.path, size * 512 if size is not None else st.st_size))
    return out


def main():
    scan.utf8_stdout()
    ap = argparse.ArgumentParser(description="%s 移进回收站：不永久删除" % scan.BANNER)
    ap.add_argument("--auto", metavar="JSON", help="只清 scan.py 结果里\"直接清\"那一类")
    ap.add_argument("--paths", nargs="+", help="清这几项（用户点了头的）")
    ap.add_argument("--within", help="放项目的文件夹（用来判断归哪一类）")
    ap.add_argument("--yes", action="store_true", help="用户已经点头：允许清\"要确认\"和\"认不出\"的")
    ap.add_argument("--older-than", type=int, metavar="DAYS", help="只清这个天数以前改过的文件（配 --paths，文件夹留着）")
    ap.add_argument("--dry-run", action="store_true", help="只说会清哪些，不动手")
    ap.add_argument("--version", action="version", version=scan.BANNER)
    a = ap.parse_args()
    if bool(a.auto) == bool(a.paths):
        ap.error("--auto 和 --paths 二选一")
    if a.older_than is not None:
        if not a.paths:
            ap.error("--older-than 只能和 --paths 一起用")
        if a.older_than < 1:
            ap.error("--older-than 要给一个大于 0 的天数")

    now = time.time()
    plan = []  # (路径, 类, 为什么)
    if a.auto:
        with open(a.auto, encoding="utf-8") as f:
            data = json.load(f)
        if data.get("tool") != scan.__tool__:
            ap.error("这不是 %s 的 scan.py 存的结果" % scan.__tool__)
        ws = data.get("root")
        for it in data.get("items", []):
            if it.get("tier") == "auto":
                plan.append(it["path"])
        rows = []
        for p in plan:
            t, why = scan.classify_path(p, ws)
            if t != "auto":
                rows.append({"path": p, "act": "skip", "why": "重新判断不是\"直接清\"：" + why})
                continue
            _, _, newest = scan.walk_stat(p)
            if newest > now - scan.RECENT:
                rows.append({"path": p, "act": "skip", "why": "24 小时内变过，可能正在用"})
                continue
            rows.append({"path": p, "act": "go", "why": why})
    else:
        ws = a.within and os.path.abspath(a.within)
        rows = []
        for p in a.paths:
            p = os.path.abspath(p)
            t, why = scan.classify_path(p, ws)
            if t == "never":
                rows.append({"path": p, "act": "refuse", "why": why})
            elif a.older_than is not None:
                if not a.yes:
                    rows.append({"path": p, "act": "ask",
                                 "why": "%s，%s；用户点头后加 --yes" % (scan.TIER_NAME[t], why)})
                else:
                    rows.append({"path": p, "act": "age", "why": why})
            elif t == "auto" or a.yes:
                rows.append({"path": p, "act": "go", "why": why})
            else:
                rows.append({"path": p, "act": "ask",
                             "why": "%s，%s；用户点头后加 --yes" % (scan.TIER_NAME[t], why)})

    print("== %s · 移进回收站%s ==" % (scan.BANNER, "（只看不动）" if a.dry_run else ""))
    done = fail = 0
    freed = 0
    done_files = 0
    for row in rows:
        p, act, why = row["path"], row["act"], row["why"]
        if not os.path.lexists(p):
            print("已经不在了  %s" % p)
            continue
        if act == "refuse":
            print("不能删，没动  %s（%s）" % (p, why))
            continue
        if act in ("ask", "skip"):
            print("跳过  %s（%s）" % (p, why))
            continue
        if act == "age":
            picked = older_files(p, a.older_than, now)
            if not picked:
                print("没有 %d 天以前改过的文件，没动  %s" % (a.older_than, p))
                continue
            sizes = dict(picked)
            total = sum(sizes.values())
            if a.dry_run:
                print("会清  %s：%d 个文件，%s（保留近 %d 天）" % (p, len(picked), scan.fmt(total), a.older_than))
                continue
            ok, bad = to_trash_many([f for f, _ in picked])
            count = len(ok)
            freed += sum(sizes.get(f, 0) for f in ok)
            done += 1
            done_files += count
            print("已移进回收站  %s：%d 个文件，%s" % (p, count, scan.fmt(sum(sizes.get(f, 0) for f in ok))))
            if bad:
                fail += 1
                print("没清成  %s：%s" % (bad[0][0], bad[0][1]))
                print("停下：移不进回收站的不改成永久删除，请问用户怎么办。")
                break
            continue
        size, _, _ = scan.walk_stat(p)
        if a.dry_run:
            print("会清  %s  %s（%s）" % (p, scan.fmt(size), why))
            continue
        err = to_trash(p)
        if err:
            fail += 1
            print("没清成  %s：%s" % (p, err))
            print("停下：移不进回收站的不改成永久删除，请问用户怎么办。")
            break
        done += 1
        freed += size
        print("已移进回收站  %s  %s" % (p, scan.fmt(size)))
    if not a.dry_run:
        print("")
        if done_files:
            print("清了 %d 项、%d 个文件，显示合计 %s。都在回收站里，删错了可以\"放回原处\"；清空回收站才真腾出来。"
                  % (done, done_files, scan.fmt(freed)))
        else:
            print("清了 %d 项，显示合计 %s。都在回收站里，删错了可以\"放回原处\"；清空回收站才真腾出来。" % (done, scan.fmt(freed)))
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
