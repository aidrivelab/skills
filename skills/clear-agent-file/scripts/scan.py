#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ------------------------------------------------------------------
#  AIDriveLab · clear-agent-file
#  AI 工作垃圾清理 · 空间体检脚本（只读）
#  Copyright (c) 2026 AIDriveLab（AI驱动创新）. All rights reserved.
# ------------------------------------------------------------------
"""空间体检（只读）。

只看文件夹的名字、大小和改动时间：不打开任何文件的内容，不删、不改、不移动任何东西。
支持 Windows、macOS、Linux。

用法（Windows 把 python3 换成 python 或 py -3）：
  python3 scan.py <放项目的文件夹>               只查这个文件夹
  python3 scan.py <放项目的文件夹> --home        连同 AI 软件自己的文件夹、公共缓存一起查
  python3 scan.py --paths <路径1> <路径2> … --within <放项目的文件夹>
                                                 量这几样一起清掉能腾出多少，并报每样归哪一类
  加 --json <文件> 把结果另存一份（trash.py --auto 要用）

三类：
  直接清 = 一定能自己长回来的缓存、临时文件、日志，而且 24 小时没变过。
  要确认 = 删了能装回来但要花时间的，或者里面可能有成品、没提交的改动。
  不能删 = 存档、登录信息、设置、聊天记录、记忆、技能，以及认不出的东西。

两个数：
  显示 = 文件夹上写的大小（一份一份加起来）。
  真占 = 按硬盘上的真实位置去重以后的大小。苹果电脑上复制出来的文件，
         硬盘并不真存第二份，所以"真占"可能比"显示"小很多。
  别的系统量不了真实位置，两个数一样。
"""
import argparse
import json
import os
import shutil
import struct
import sys
import tempfile
import time

__brand__ = "AIDriveLab"
__tool__ = "clear-agent-file"
__version__ = "1.1.0"
BANNER = "%s · %s v%s" % (__brand__, __tool__, __version__)

IS_MAC = sys.platform == "darwin"
IS_WIN = os.name == "nt"
try:
    import fcntl
except ImportError:  # Windows
    fcntl = None

G = 1024 ** 3
M = 1024 ** 2
RECENT = 24 * 3600  # 24 小时内还在变的，不算"直接清"

# ---------- 项目里认哪些文件夹名 ----------
P_AUTO = {".cache", ".parcel-cache", ".turbo", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".gradle",
          "__pycache__", ".hypothesis", ".nyc_output"}
KIT = {"node_modules"}  # 另外：里面有 pyvenv.cfg 的文件夹也算工具包（Python 的）
BUILD = {"dist", "build", "out", ".next", ".nuxt", ".output", ".svelte-kit", "release"}
DRAFT = {"qa", "草稿", "drafts", "draft", "tmp", "temp", "screenshots", "test-results",
         "playwright-report", "blob-report", "coverage", ".playwright-mcp", ".ipynb_checkpoints"}
WORKTREE = {".worktrees", "worktrees"}
SAVE = {".git"}
# 打包结果和过程文件里，这些后缀的大文件可能是成品，要单独挑出来给用户看
PRODUCT_EXT = {".mp4", ".mov", ".mkv", ".webm", ".gif", ".dmg", ".pkg", ".exe", ".msi", ".apk",
               ".ipa", ".zip", ".7z", ".rar", ".pdf", ".pptx", ".docx", ".xlsx", ".psd", ".wav", ".mp3"}
PRODUCT_MIN = 5 * M

# ---------- AI 软件自己的文件夹 ----------
# 用户文件夹里名字带点的
AGENT_HOME = {
    ".claude", ".codex", ".gemini", ".kiro", ".cursor", ".windsurf", ".codeium", ".qwen", ".qwen-agent",
    ".qoder", ".qoder-cn", ".qoder-cli", ".qoderwork", ".qoderworkcn", ".qwenworkcn", ".trae", ".trae-cn",
    ".codebuddy", ".copilot", ".continue", ".augment", ".lingma", ".iflow", ".kimi", ".kimi-work", ".roo",
    ".kilocode", ".cline", ".factory", ".openhands", ".aider", ".aider-desk", ".zencoder", ".junie",
    ".tabnine", ".grok", ".opencode", ".goose", ".amp", ".crush", ".workbuddy", ".openclaw", ".hermes",
    ".agents", ".zcode", ".forge", ".vibe", ".rovodev", ".ona", ".neovate", ".kode", ".pochi", ".autohand",
    ".commandcode", ".atomcode", ".codeartsdoer", ".codemaker", ".codestudio", ".reasonix",
    ".antigravity-ide",
}
# 软件存资料的地方（AppData、Application Support、.config）里，名字带这些词的算 AI 软件
APP_WORDS = ("claude", "cursor", "windsurf", "kiro", "trae", "qoder", "codebuddy", "lingma", "zcode",
             "opencode", "agnescode", "atomcode", "codex", "gemini", "copilot", "cline", "antigravity")
APP_EXACT = {"code", "code - insiders", "vscodium"}  # VS Code 本体，AI 插件的缓存也在里面
# 这些名字的子文件夹是缓存、临时文件、日志：一定能自己长回来
AUTO_CHILD = {"tmp", ".tmp", "temp", ".temp", "cache", ".cache", "caches", "shell-snapshots", "logs", "log",
              "debug", "crashes", "crashpad", "crash reports", "diagnostics", "traces",
              "code cache", "gpucache", "dawncache", "dawngraphitecache", "dawnwebgpucache", "shadercache",
              "grshadercache", "graphitedawncache", "cacheddata", "cachedextensionvsixs"}
# 这些删了能回来，但要花时间，或者可能有没提交的改动
CONFIRM_CHILD = {"downloads", "worktrees", "file-history", ".thumbnails", "updates"}
# 剪贴板图片：旧对话可能还引用，按修改时间分档让用户选
CLIP_DIRS = {"clipboard-images", "pasted-images"}
CLIP_KEEP_DAYS = (30, 90)
# 个别软件的例外：Gemini CLI 一系把保存的对话和存档点放在 tmp 里
AGENT_OVERRIDE = {n: {"tmp": "confirm"} for n in (".gemini", ".qwen", ".iflow", ".qoder", ".qoder-cn", ".qoder-cli")}

# ---------- 绝对不碰的 ----------
SECRET_DIRS = {".git", ".ssh", ".gnupg", ".aws", ".azure", ".kube", ".docker"}
SECRET_WORDS = ("auth", "token", "cred", "secret", "oauth", "keychain", "password", "apikey", "api_key")
SECRET_EXT = {".pem", ".key", ".p12", ".pfx"}

LABEL = {"pcache": "项目里的缓存", "kitcache": "工具包里的缓存", "kit": "工具包", "build": "打包结果",
         "draft": "过程文件", "worktree": "工作副本", "save": "存档",
         "atmp": "AI 软件的缓存、临时文件、日志", "aold": "AI 软件的下载包、备份、截图、工作副本",
         "clip": "AI 软件的剪贴板图片",
         "shared": "公共工具缓存", "systemp": "系统临时文件夹里的大件"}
TIER_NAME = {"auto": "直接清", "confirm": "要确认", "never": "不能删", "unknown": "认不出"}

HOME = os.path.expanduser("~")


def _places():
    j = os.path.join
    if IS_WIN:
        ad = os.environ.get("APPDATA") or j(HOME, "AppData", "Roaming")
        la = os.environ.get("LOCALAPPDATA") or j(HOME, "AppData", "Local")
        return [ad, la], [j(HOME, ".cache")], j(la, "Temp"), la
    if IS_MAC:
        lib = j(HOME, "Library")
        return ([j(lib, "Application Support")], [j(lib, "Caches"), j(lib, "Logs"), j(HOME, ".cache")],
                tempfile.gettempdir(), None)
    return [j(HOME, ".config"), j(HOME, ".local", "share")], [j(HOME, ".cache")], "/tmp", None


APP_ROOTS, CACHE_ROOTS, TEMP_ROOT, _LOCAL = _places()


def _shared():
    """整台电脑共用的工具缓存：(是什么, 在哪)。"""
    j = os.path.join
    c = [("npm 下载缓存", j(HOME, ".npm")), ("模型下载缓存（huggingface，重下很慢）", j(HOME, ".cache", "huggingface")),
         ("puppeteer 下载的浏览器", j(HOME, ".cache", "puppeteer")), ("bun 下载缓存", j(HOME, ".bun", "install", "cache")),
         ("gradle 下载缓存", j(HOME, ".gradle", "caches"))]
    if IS_WIN:
        c += [("npm 下载缓存", j(_LOCAL, "npm-cache")), ("pnpm 工具包仓库", j(_LOCAL, "pnpm", "store")),
              ("pnpm 缓存", j(_LOCAL, "pnpm-cache")), ("yarn 下载缓存", j(_LOCAL, "Yarn", "Cache")),
              ("pip 下载缓存", j(_LOCAL, "pip", "Cache")), ("uv 下载缓存", j(_LOCAL, "uv", "cache")),
              ("playwright 下载的浏览器", j(_LOCAL, "ms-playwright"))]
    elif IS_MAC:
        lc = j(HOME, "Library", "Caches")
        c += [("pnpm 工具包仓库", j(HOME, "Library", "pnpm", "store")), ("yarn 下载缓存", j(lc, "Yarn")),
              ("pip 下载缓存", j(lc, "pip")), ("uv 下载缓存", j(HOME, ".cache", "uv")),
              ("playwright 下载的浏览器", j(lc, "ms-playwright"))]
    else:
        c += [("pnpm 工具包仓库", j(HOME, ".local", "share", "pnpm", "store")), ("yarn 下载缓存", j(HOME, ".cache", "yarn")),
              ("pip 下载缓存", j(HOME, ".cache", "pip")), ("uv 下载缓存", j(HOME, ".cache", "uv")),
              ("playwright 下载的浏览器", j(HOME, ".cache", "ms-playwright"))]
    return c


SHARED = _shared()


def utf8_stdout():
    """Windows 管道里默认不是 UTF-8，中文会乱码。"""
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def fmt(n):
    if n >= G:
        return "%.1f G" % (n / G)
    if n >= M:
        return "%.0f M" % (n / M)
    return "%.0f K" % (n / 1024)


def norm(p):
    return os.path.normcase(os.path.abspath(p))


def under(p, root):
    np, nr = norm(p), norm(root)
    return np == nr or np.startswith(nr.rstrip(os.sep) + os.sep)


def rel_parts(p, root):
    """p 在 root 里面（不等于 root）就返回中间那几层名字，否则 None。"""
    if not root or not under(p, root) or norm(p) == norm(root):
        return None
    return os.path.relpath(norm(p), norm(root)).split(os.sep)


def app_match(name):
    n = name.lower()
    return n in APP_EXACT or any(w in n for w in APP_WORDS)


def tier_of_child(root_name, child):
    """AI 软件文件夹里第一层的某一项，归哪一类。认不出的一律"不能删"。"""
    c = child.lower()
    ov = AGENT_OVERRIDE.get(root_name.lower(), {})
    if c in ov:
        return ov[c]
    if c in AUTO_CHILD:
        return "auto"
    if c in CLIP_DIRS:
        return "confirm"
    if c in CONFIRM_CHILD or "backup" in c or "screenshot" in c:
        return "confirm"
    return "never"


def agent_spot(p):
    """p 在不在某个 AI 软件自己的文件夹里。在就返回 (根, 根的种类, 第一层子项名或 None)。"""
    for r in CACHE_ROOTS:
        sub = rel_parts(p, r)
        if sub and app_match(sub[0]):
            return os.path.join(r, sub[0]), "cachedir", (sub[1] if len(sub) > 1 else None)
    for r in APP_ROOTS:
        sub = rel_parts(p, r)
        if sub and app_match(sub[0]):
            kind = "updater" if sub[0].lower().endswith("-updater") else "appdir"
            return os.path.join(r, sub[0]), kind, (sub[1] if len(sub) > 1 else None)
    sub = rel_parts(p, HOME)
    if sub and sub[0].lower() in AGENT_HOME:
        return os.path.join(HOME, sub[0]), "home", (sub[1] if len(sub) > 1 else None)
    return None


def _protected(workspace):
    s = [HOME, TEMP_ROOT] + APP_ROOTS + CACHE_ROOTS
    for n in ("Desktop", "Documents", "Downloads", "Pictures", "Movies", "Music", "Videos", "OneDrive",
              "Library", "AppData", ".config", ".local", os.path.join(".local", "share")):
        s.append(os.path.join(HOME, n))
    if workspace:
        s.append(workspace)
    return {norm(x) for x in s if x}


def is_secret_name(name):
    n = name.lower()
    return (n.startswith(".env") or n.startswith("id_rsa") or n.startswith("id_ed25519")
            or os.path.splitext(n)[1] in SECRET_EXT or any(w in n for w in SECRET_WORDS))


def classify_path(p, workspace=None):
    """只按名字和位置判断一样东西归哪一类，不看内容。返回 (类, 为什么)。

    类：auto 直接清 / confirm 要确认 / never 不能删 / unknown 认不出（用户点名才清）。"""
    np = norm(p)
    if os.path.dirname(np) == np or np in _protected(workspace):
        return "never", "整块的大文件夹，不能整个端走"
    parts = np.split(os.sep)
    if any(x.lower() in SECRET_DIRS for x in parts):
        return "never", "存档（.git）或登录钥匙所在的文件夹"
    if is_secret_name(os.path.basename(np)):
        return "never", "看名字像登录信息或密钥"
    for label, sp in SHARED:
        if under(np, sp):
            return "confirm", "公共工具缓存：" + label
    spot = agent_spot(np)
    if spot:
        root, rk, child = spot
        if rk == "cachedir":
            return "auto", "AI 软件的缓存"
        if rk == "updater":
            return "confirm", "AI 软件下载的更新包"
        if child is None:
            return "never", "整个 AI 软件的文件夹"
        t = tier_of_child(os.path.basename(root), child)
        confirm_why = ("AI 软件的剪贴板图片（旧对话可能引用）" if child.lower() in CLIP_DIRS
                       else "AI 软件的下载包、备份、截图或工作副本")
        return t, {"auto": "AI 软件的缓存、临时文件或日志",
                   "confirm": confirm_why,
                   "never": "AI 软件自己的数据（聊天记录、登录、设置、记忆、技能等）"}[t]
    in_ws = bool(workspace and under(np, workspace))
    hit = _project_rule(parts, len(norm(workspace).split(os.sep)) if in_ws else len(parts) - 1)
    if hit and in_ws:
        return hit
    if under(np, TEMP_ROOT):
        return "confirm", "系统临时文件夹里的东西"
    hp = rel_parts(np, HOME)
    if hp and hp[0].startswith("."):
        return "never", "用户文件夹里认不出的隐藏文件夹"
    if any(under(np, r) for r in APP_ROOTS + CACHE_ROOTS):
        return "never", "软件存资料的地方，认不出是哪个软件的"
    return hit or ("unknown", "认不出是什么；用户点名要清才清")


def _project_rule(parts, start):
    """只看 start 以后那几层的名字（放项目的文件夹以外的上层不算）。"""
    for i in range(len(parts) - 1, start - 1, -1):
        n = parts[i].lower()
        if n in P_AUTO:
            return "auto", "项目里的缓存"
        if n in KIT or os.path.isfile(os.path.join(os.sep.join(parts[:i + 1]) + os.sep, "pyvenv.cfg")):
            return "confirm", "工具包"
        if n in BUILD:
            return "confirm", "打包结果（成品可能混在里面）"
        if n in DRAFT:
            return "confirm", "过程文件"
        if n in WORKTREE:
            return "confirm", "工作副本（可能有没提交的改动）"
    return None


def extents(path, size):
    """这个文件在硬盘上的真实位置（只读位置，不读内容）。读不到返回 None。"""
    if not (IS_MAC and fcntl):
        return None
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    except OSError:
        return None
    out = []
    off = 0
    try:
        while off < size:
            try:
                r = fcntl.fcntl(fd, 65, struct.pack("<Iqq", 0, size - off, off))  # F_LOG2PHYS_EXT
            except OSError:
                return None
            _, n, dev = struct.unpack("<Iqq", r)
            if n <= 0 or dev <= 0:
                return None
            n = min(n, size - off)
            out.append((dev, dev + ((n + 4095) // 4096) * 4096))
            off += n
    finally:
        os.close(fd)
    return out


class Meter:
    """量一批"东西"（每样是一个文件夹或文件）：显示多大、独占多少、合起来真占多少、最近一次改动。"""

    def __init__(self, physical=True):
        self.physical = physical and IS_MAC and fcntl is not None
        self.items = []      # 每样：{path, kind, shown, solo(读不到位置的部分), files, newest, products}
        self.events = []     # 位置事件，整数编码：位置<<23 | 第几样<<1 | 是不是结尾
        self.seen = set()

    def add(self, path, kind, skip=None, want_products=False, extra=None):
        idx = len(self.items)
        it = {"path": path, "kind": kind, "shown": 0, "solo": 0, "files": 0, "newest": 0, "products": []}
        if extra:
            it.update(extra)
        self.items.append(it)
        stack = [path]
        if os.path.isfile(path) and not os.path.islink(path):
            self._file(path, it, idx, want_products)
            return it
        while stack:
            d = stack.pop()
            try:
                entries = list(os.scandir(d))
            except OSError:
                continue
            for e in entries:
                try:
                    if e.is_symlink():
                        continue
                    if e.is_dir(follow_symlinks=False):
                        if skip and e.path in skip:
                            continue
                        stack.append(e.path)
                    elif e.is_file(follow_symlinks=False):
                        self._file(e.path, it, idx, want_products)
                except OSError:
                    continue
        return it

    def _file(self, p, it, idx, want_products):
        try:
            st = os.lstat(p)
        except OSError:
            return
        key = (st.st_dev, st.st_ino)
        if st.st_ino and key in self.seen:
            return
        self.seen.add(key)
        size = getattr(st, "st_blocks", None)
        size = size * 512 if size is not None else st.st_size
        it["shown"] += size
        it["files"] += 1
        it["newest"] = max(it["newest"], st.st_mtime)
        if want_products and st.st_size >= PRODUCT_MIN and os.path.splitext(p)[1].lower() in PRODUCT_EXT:
            it["products"].append((st.st_size, p))
        if not self.physical or size == 0:
            if not self.physical:
                it["solo"] += size
            return
        ex = extents(p, st.st_size)
        if ex is None:
            it["solo"] += size  # 读不到位置，按独占算
            return
        for a, b in ex:
            self.events.append((a << 23) | (idx << 1))
            self.events.append((b << 23) | (idx << 1) | 1)

    def finish(self, groups=None):
        """算出每样独占多少、每一类真占多少、全部合起来真占多少。

        groups：每样东西归哪一组（safe / confirm / other）。给了就多算两个数：
        只清 safe 能腾出多少；safe 和 confirm 一起清能腾出多少。"""
        n = len(self.items)
        g_safe = g_both = 0
        if groups:
            for i, it in enumerate(self.items):
                if groups[i] == "safe":
                    g_safe += it["solo"]
                if groups[i] != "other":
                    g_both += it["solo"]
            grp_active = {"safe": 0, "confirm": 0, "other": 0}
        excl = [it["solo"] for it in self.items]
        kinds = sorted({it["kind"] for it in self.items})
        kind_of = [it["kind"] for it in self.items]
        union_kind = {k: sum(it["solo"] for it in self.items if it["kind"] == k) for k in kinds}
        union_all = sum(it["solo"] for it in self.items)
        only_kind = dict(union_kind)  # 只有这一类占着的部分
        if self.events:
            self.events.sort()
            active = {}          # 第几样 -> 叠了几层
            kind_active = {}     # 类 -> 有几样在场
            prev = None
            mask = (1 << 22) - 1
            for ev in self.events:
                pos = ev >> 23
                idx = (ev >> 1) & mask
                end = ev & 1
                if prev is not None and pos > prev and active:
                    seg = pos - prev
                    union_all += seg
                    if len(active) == 1:
                        excl[next(iter(active))] += seg
                    live = [k for k, c in kind_active.items() if c]
                    for k in live:
                        union_kind[k] += seg
                    if len(live) == 1:
                        only_kind[live[0]] += seg
                    if groups and not grp_active["other"]:
                        g_both += seg
                        if not grp_active["confirm"]:
                            g_safe += seg
                k = kind_of[idx]
                if end:
                    c = active.get(idx, 0) - 1
                    if c <= 0:
                        active.pop(idx, None)
                        kind_active[k] = kind_active.get(k, 1) - 1
                        if groups:
                            grp_active[groups[idx]] -= 1
                    else:
                        active[idx] = c
                else:
                    if idx not in active:
                        kind_active[k] = kind_active.get(k, 0) + 1
                        if groups:
                            grp_active[groups[idx]] += 1
                    active[idx] = active.get(idx, 0) + 1
                prev = pos
            self.events = []
        for i, it in enumerate(self.items):
            it["excl"] = excl[i]
            it["products"] = [{"size": s, "path": p} for s, p in sorted(it["products"], reverse=True)[:8]]
        return {"by_kind": union_kind, "only_kind": only_kind, "all": union_all, "items": n,
                "safe": g_safe, "both": g_both}


def find_items(root, max_depth=6):
    """在放项目的文件夹里找这几样东西。找到就不再往里走。"""
    found = []  # (path, kind, project)
    root = os.path.abspath(root)

    def project_of(p):
        rel = os.path.relpath(p, root).split(os.sep)
        return rel[0] if len(rel) > 1 else "（最外层）"

    def walk(d, depth):
        try:
            entries = [e for e in os.scandir(d)]
        except OSError:
            return
        for e in entries:
            try:
                if e.is_symlink() or not e.is_dir(follow_symlinks=False):
                    continue
            except OSError:
                continue
            name = e.name
            low = name.lower()
            if name in KIT:
                found.append((e.path, "kit", project_of(e.path)))
                c = os.path.join(e.path, ".cache")
                if os.path.isdir(c) and not os.path.islink(c):
                    found.append((c, "kitcache", project_of(e.path)))
                continue
            if os.path.exists(os.path.join(e.path, "pyvenv.cfg")):
                found.append((e.path, "kit", project_of(e.path)))
                continue
            if name in SAVE:
                found.append((e.path, "save", project_of(e.path)))
                continue
            if name in P_AUTO:
                found.append((e.path, "pcache", project_of(e.path)))
                continue
            if name in BUILD:
                found.append((e.path, "build", project_of(e.path)))
                continue
            if low in DRAFT:
                found.append((e.path, "draft", project_of(e.path)))
                continue
            if low in WORKTREE:
                found.append((e.path, "worktree", project_of(e.path)))
                continue
            if depth < max_depth:
                walk(e.path, depth + 1)

    walk(root, 1)
    return root, found


def last_touched(project_dir):
    """项目最近一次改动（只看最外面两层的文件时间，不进工具包、存档这些）。"""
    newest = 0
    skipnames = KIT | SAVE | P_AUTO | BUILD
    try:
        for e in os.scandir(project_dir):
            if e.name in skipnames or e.is_symlink():
                continue
            try:
                newest = max(newest, e.stat(follow_symlinks=False).st_mtime)
                if e.is_dir(follow_symlinks=False):
                    for e2 in os.scandir(e.path):
                        if not e2.is_symlink() and e2.name not in skipnames:
                            newest = max(newest, e2.stat(follow_symlinks=False).st_mtime)
            except OSError:
                continue
    except OSError:
        pass
    return newest


def walk_stat(path):
    """只加显示大小、数文件、找最近一次改动，不量真实位置。返回 (大小, 文件数, 最近改动)。"""
    total = files = 0
    newest = 0.0
    if os.path.islink(path):
        return 0, 0, 0.0
    if os.path.isfile(path):
        try:
            st = os.lstat(path)
            return (getattr(st, "st_blocks", 0) * 512) or st.st_size, 1, st.st_mtime
        except OSError:
            return 0, 0, 0.0
    stack = [path]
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
                    else:
                        st = e.stat(follow_symlinks=False)
                        b = getattr(st, "st_blocks", None)
                        total += b * 512 if b is not None else st.st_size
                        files += 1
                        newest = max(newest, st.st_mtime)
                except OSError:
                    continue
    return total, files, newest


def _entries(d, dirs_only=False):
    out = []
    try:
        for e in os.scandir(d):
            try:
                if e.is_symlink() or (dirs_only and not e.is_dir(follow_symlinks=False)):
                    continue
            except OSError:
                continue
            out.append(e)
    except OSError:
        pass
    return out


def rel_home(p):
    sub = rel_parts(p, HOME)
    return os.path.join("~", os.path.relpath(p, HOME)) if sub else p


def agent_roots():
    """找出这台电脑上 AI 软件自己的文件夹。返回 [(显示名, 路径, 种类)]。"""
    out = []
    for e in _entries(HOME, dirs_only=True):
        if e.name.lower() in AGENT_HOME:
            out.append((e.name, e.path, "home"))
    for r in CACHE_ROOTS:
        for e in _entries(r, dirs_only=True):
            if app_match(e.name):
                out.append((rel_home(e.path), e.path, "cachedir"))
    for r in APP_ROOTS:
        for e in _entries(r, dirs_only=True):
            if app_match(e.name):
                out.append((rel_home(e.path), e.path, "updater" if e.name.lower().endswith("-updater") else "appdir"))
    return out


def clip_buckets(path, now=None):
    """按修改时间给剪贴板图片分档：清 30 天前、清 90 天前、全部。返回每档的文件数和大小。"""
    now = time.time() if now is None else now
    cut30 = now - CLIP_KEEP_DAYS[0] * 86400
    cut90 = now - CLIP_KEEP_DAYS[1] * 86400
    b = {"older_30d": [0, 0], "older_90d": [0, 0], "all": [0, 0]}
    stack = [path]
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
                size = getattr(st, "st_blocks", None)
                size = size * 512 if size is not None else st.st_size
                b["all"][0] += 1
                b["all"][1] += size
                if st.st_mtime < cut30:
                    b["older_30d"][0] += 1
                    b["older_30d"][1] += size
                if st.st_mtime < cut90:
                    b["older_90d"][0] += 1
                    b["older_90d"][1] += size
    return {k: {"files": v[0], "shown": v[1]} for k, v in b.items()}


def scan_home(hm):
    """把用户文件夹里该量的都加进 hm。返回"不能删"那部分的报告。"""
    res = {"agent_data": [], "hidden": [], "trash": None}
    for disp, path, rk in agent_roots():
        if rk in ("cachedir", "updater"):
            it = hm.add(path, "atmp" if rk == "cachedir" else "aold", extra={"project": disp})
            it["tier"] = "auto" if rk == "cachedir" else "confirm"
            continue
        keep = {"name": disp, "path": path, "shown": 0, "children": []}
        for e in _entries(path):
            t = tier_of_child(os.path.basename(path), e.name)
            if t == "never":
                s, _, _ = walk_stat(e.path)
                keep["shown"] += s
                keep["children"].append({"name": e.name, "shown": s})
            else:
                kind = "atmp" if t == "auto" else ("clip" if e.name.lower() in CLIP_DIRS else "aold")
                it = hm.add(e.path, kind, extra={"project": disp})
                it["tier"] = t
                if kind == "clip":
                    it["buckets"] = clip_buckets(e.path)
        keep["children"] = sorted(keep["children"], key=lambda x: -x["shown"])[:5]
        if keep["shown"]:
            res["agent_data"].append(keep)
    res["agent_data"].sort(key=lambda x: -x["shown"])
    seen = []
    for label, p in SHARED:
        if os.path.isdir(p) and not any(under(p, s) for s in seen):
            seen.append(p)
            it = hm.add(p, "shared", extra={"project": label})
            it["tier"] = "confirm"
    for e in _entries(TEMP_ROOT):
        s, _, _ = walk_stat(e.path)
        if s >= 200 * M:
            it = hm.add(e.path, "systemp", extra={"project": "系统临时文件夹"})
            it["tier"] = "confirm"
    # 认不出的隐藏文件夹，超过 1G 的只报大小
    skip = {".cache", ".config", ".local", ".npm", ".trash"}
    for e in _entries(HOME, dirs_only=True):
        n = e.name.lower()
        if not n.startswith(".") or n in AGENT_HOME or n in skip or any(under(s, e.path) for s in seen):
            continue
        s, _, _ = walk_stat(e.path)
        if s >= 1 * G:
            res["hidden"].append({"name": e.name, "shown": s})
    res["hidden"].sort(key=lambda x: -x["shown"])
    # 回收站（读不到就写读不到）
    trash = None
    if IS_MAC:
        trash = os.path.join(HOME, ".Trash")
    elif not IS_WIN:
        trash = os.path.join(HOME, ".local", "share", "Trash", "files")
    if trash and os.path.isdir(trash):
        try:
            os.listdir(trash)
            s, n, _ = walk_stat(trash)
            res["trash"] = {"shown": s, "files": n}
        except OSError:
            res["trash"] = "读不到（系统不让看）"
    else:
        res["trash"] = "读不到（Windows 上请打开回收站看属性）" if IS_WIN else "读不到"
    return res


def main():
    utf8_stdout()
    ap = argparse.ArgumentParser(description="%s 空间体检：只看大小，不删任何东西" % BANNER)
    ap.add_argument("root", nargs="?", help="放项目的文件夹")
    ap.add_argument("--home", action="store_true", help="连同 AI 软件自己的文件夹、公共缓存一起查")
    ap.add_argument("--paths", nargs="+", help="量这几样一起清掉能腾出多少")
    ap.add_argument("--within", help="配合 --paths：把这个文件夹里别的东西也看一遍，扣掉它们还连着的部分")
    ap.add_argument("--json", help="把结果另存成 JSON（trash.py --auto 要用）")
    ap.add_argument("--depth", type=int, default=6)
    ap.add_argument("--old-days", type=int, default=30, help="多少天没改算老项目（默认 30）")
    ap.add_argument("--version", action="version", version=BANNER)
    a = ap.parse_args()
    t0 = time.time()
    now = time.time()
    out = {"tool": __tool__, "brand": __brand__, "version": __version__,
           "platform": sys.platform, "physical": bool(IS_MAC and fcntl)}

    if a.paths:
        m = Meter()
        sel = [os.path.abspath(p) for p in a.paths]
        for p in sel:
            m.add(p, "sel")
        if a.within:
            m.add(os.path.abspath(a.within), "other", skip=set(sel))
        u = m.finish()
        shown = sum(it["shown"] for it in m.items if it["kind"] == "sel")
        print("== %s · 量要清的几项 ==" % BANNER)
        for p in sel:
            t, why = classify_path(p, a.within and os.path.abspath(a.within))
            print("%s  [%s] %s" % (p, TIER_NAME[t], why))
        if a.within:
            real = u["only_kind"].get("sel", 0)
            print("这 %d 样，显示合计 %s；一起清掉，能腾出约 %s。" % (len(sel), fmt(shown), fmt(real)))
            print("（已经扣掉 %s 里别的东西还连着的部分。这个文件夹以外如果还有复制品，会再少一些。清完以整块硬盘剩多少为准。）" % a.within)
        else:
            real = u["by_kind"].get("sel", 0)
            print("这 %d 样，显示合计 %s；一起清掉，最多能腾出 %s。" % (len(sel), fmt(shown), fmt(real)))
            print("（别处如果还有它们的复制品，腾出来的会更少。加 --within <放项目的文件夹> 可以扣掉。清完以整块硬盘剩多少为准。）")
        out.update({"shown": shown, "reclaim": real})
        if a.json:
            with open(a.json, "w", encoding="utf-8") as f:
                json.dump(out, f, ensure_ascii=False, indent=1)
        return

    if not a.root:
        ap.error("要给一个放项目的文件夹")
    root, found = find_items(a.root, a.depth)
    out["root"] = root
    du = shutil.disk_usage(root)
    out["disk"] = {"total": du.total, "free": du.free}
    print("== %s · 空间体检（只看不删）==" % BANNER)
    print("整块硬盘 %s，现在还剩 %s。" % (fmt(du.total), fmt(du.free)))
    print("查的文件夹：%s" % root)
    if not out["physical"]:
        print("这台电脑量不了硬盘上的真实位置，下面的「真占」和「显示」是同一个数。")

    # ---- 项目里 ----
    pm = Meter()
    cache_under = {}
    for p, kind, proj in found:
        if kind == "kitcache":
            cache_under[os.path.dirname(p)] = p
    for p, kind, proj in found:
        skip = {cache_under[p]} if kind == "kit" and p in cache_under else None
        pm.add(p, kind, skip=skip, want_products=kind in ("build", "draft", "worktree"), extra={"project": proj})
    projects = {}
    for it in pm.items:
        projects.setdefault(it["project"], []).append(it)
    proj_info = {}
    for name in projects:
        if name == "（最外层）":
            continue
        lt = last_touched(os.path.join(root, name))
        proj_info[name] = {"days_idle": int((now - lt) / 86400) if lt else None}

    def is_old(name):
        d = proj_info.get(name, {}).get("days_idle")
        return d is not None and d >= a.old_days

    for it in pm.items:
        k = it["kind"]
        if k in ("pcache", "kitcache"):
            it["tier"] = "auto"
        elif k == "kit":
            it["tier"] = "confirm" if is_old(it["project"]) else "active"
        elif k in ("build", "draft", "worktree"):
            it["tier"] = "confirm"
        else:
            it["tier"] = "never"

    # ---- 用户文件夹里 ----
    hm = Meter(physical=False)
    home = scan_home(hm) if a.home else None

    for it in pm.items + hm.items:
        it["recent"] = bool(it["tier"] == "auto" and it["newest"] > now - RECENT)
        if it["recent"]:
            it["tier"] = "confirm"  # 24 小时内还在变，可能正在用

    def grp(t):
        return {"auto": "safe", "confirm": "confirm"}.get(t, "other")

    pu = pm.finish([grp(it["tier"]) for it in pm.items])
    hu = hm.finish([grp(it["tier"]) for it in hm.items])
    items = pm.items + hm.items
    auto_its = [it for it in items if it["tier"] == "auto"]
    conf_its = [it for it in items if it["tier"] == "confirm"]
    r_auto = pu["safe"] + hu["safe"]
    r_both = pu["both"] + hu["both"]

    def where(it):
        p = it["path"]
        return os.path.relpath(p, root) if under(p, root) else rel_home(p)

    def show(its, limit):
        its = sorted(its, key=lambda x: -x["shown"])
        big = [it for it in its if it["shown"] >= 10 * M][:limit]
        for it in big:
            note = "（24 小时内还在变，可能正在用）" if it.get("recent") else ""
            print("   %s  %s  显示 %s，独占 %s%s" % (LABEL[it["kind"]], where(it), fmt(it["shown"]), fmt(it["excl"]), note))
            for pr in it["products"][:5]:
                print("      可能是成品：%s（%s）" % (where({"path": pr["path"]}), fmt(pr["size"])))
        rest = len(its) - len(big)
        if rest > 0:
            print("   还有 %d 处小的，合计显示 %s" % (rest, fmt(sum(it["shown"] for it in its if it not in big))))

    print("")
    print("-- 一、直接清（一定能自己长回来，24 小时没变过；不用问，移进回收站）--")
    print("%d 处，显示 %s；一起清掉，能腾出约 %s" % (len(auto_its), fmt(sum(it["shown"] for it in auto_its)), fmt(r_auto)))
    show(auto_its, 10)

    print("")
    print("-- 二、要你确认（老项目 = %d 天以上没改的）--" % a.old_days)
    print("%d 处，显示 %s；和第一类一起清掉，能腾出约 %s（里面要留的成品得扣掉）"
          % (len(conf_its), fmt(sum(it["shown"] for it in conf_its)), fmt(r_both)))
    for k in ("kit", "build", "draft", "worktree", "pcache", "kitcache", "atmp", "aold", "clip", "shared", "systemp"):
        its = [it for it in conf_its if it["kind"] == k]
        if its:
            print("【%s】%d 处，显示 %s" % (LABEL[k], len(its), fmt(sum(it["shown"] for it in its))))
            if k == "clip":
                for it in sorted(its, key=lambda x: -x["shown"])[:5]:
                    print("   %s  显示 %s，%d 个文件" % (where(it), fmt(it["shown"]), it["files"]))
                    for label, key in (("保留近 1 个月，可清 30 天前的", "older_30d"),
                                       ("保留近 3 个月，可清 90 天前的", "older_90d"),
                                       ("全部删除", "all")):
                        bb = it.get("buckets", {}).get(key)
                        if bb:
                            print("     %s：%d 个，%s" % (label, bb["files"], fmt(bb["shown"])))
                continue
            show(its, 5)
    active = sorted({it["project"] for it in pm.items if it["tier"] == "active"})
    if active:
        print("还在做的项目，工具包没算进去：%s" % "、".join(active))

    print("")
    print("-- 三、不能删（只量了大小，没看内容）--")
    saves = [it for it in pm.items if it["kind"] == "save"]
    if saves:
        print("存档（.git）：%d 处，显示 %s" % (len(saves), fmt(sum(it["shown"] for it in saves))))
    if home:
        for x in home["agent_data"]:
            if x["shown"] < 50 * M:
                continue
            kids = "；".join("%s %s" % (c["name"], fmt(c["shown"])) for c in x["children"])
            print("AI 软件自己的数据 %s  显示 %s（%s）" % (x["name"], fmt(x["shown"]), kids))
        for x in home["hidden"]:
            print("认不出的隐藏文件夹 %s  显示 %s" % (x["name"], fmt(x["shown"])))
        print("")
        if isinstance(home["trash"], dict):
            print("回收站：%s，%d 个文件。清空了才真腾出来。" % (fmt(home["trash"]["shown"]), home["trash"]["files"]))
        else:
            print("回收站：%s" % home["trash"])

    print("")
    print("-- 按项目看（显示大小）--")
    rows = sorted(((sum(it["shown"] for it in its), name) for name, its in projects.items()), reverse=True)
    for total, name in rows[:20]:
        idle = proj_info.get(name, {}).get("days_idle")
        idle_s = "" if idle is None else ("，今天改过" if idle == 0 else "，%d 天没改" % idle)
        print("【%s】显示 %s%s" % (name, fmt(total), idle_s))
    if len(rows) > 20:
        print("（还有 %d 个项目没列）" % (len(rows) - 20))
    if out["physical"]:
        print("（显示很大、独占却是 0：说明它和别处的复制品共用硬盘上同一份。只清一处腾不出地方，几处一起清才腾得出，以合计为准。）")

    out["ready"] = {"auto": {"count": len(auto_its), "reclaim": r_auto},
                    "auto_and_confirm": {"count": len(auto_its) + len(conf_its), "reclaim": r_both},
                    "active_projects": active}
    out["projects"] = proj_info
    out["items"] = [{k: v for k, v in it.items() if k != "solo"} for it in items]
    if home:
        out["home"] = home

    print("")
    print("用时 %.0f 秒。以上只量了大小，没有删、没有改任何东西。" % (time.time() - t0))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
