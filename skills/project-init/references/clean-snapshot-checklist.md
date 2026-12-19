# 干净快照可复现必检清单

> **适用**：任何使用 `project-init` 初始化、并用 `verify-committed` 在提交快照中验收的项目。
> **目的**：避免「本机/主目录跑通，干净检出（新 worktree、新机器、CI）却失败」的假绿灯。

## 为什么会出现「本机过、干净检出挂」

干净快照（`git worktree add --detach` 检出的目标 commit）只包含受版本控制的已提交文件，且会按仓库的换行配置重新检出文件。以下两类问题在主目录里通常看不出来：

1. **换行被自动转换**：Windows 上 `core.autocrlf=true` 或 `* text=auto` 会把 LF 转成 CRLF。只要项目里对文件做 sha256、字节长度、逐字节比较（资源/题库校验、快照测试、压缩包/文本比对等），哈希值就会变化，导致校验失败。
2. **依赖被忽略目录或未提交文件**：`.temp/`、`node_modules/`、`.venv/`、`dist/`、本机缓存目录通常被 `.gitignore` 忽略，干净 worktree 里根本不存在；验证命令若直接读写这些路径就会报 `ENOENT` / 找不到文件。主目录里因为残留着这些目录，所以不会暴露。

## 必检清单

- [ ] **验证命令只依赖已提交文件**：不读写被 `.gitignore` 忽略的目录（如 `.temp/`、`node_modules/`、缓存目录）、未提交文件或主目录里的本机残留。需要临时目录时，由脚本或测试代码自己创建（系统临时目录，或自己在可写位置创建的目录），并在结束时清理。
- [ ] **需要安装/构建的步骤放进 `--setup-command` / `-SetupCommand`**：例如 `npm ci`、`pip install -r requirements.txt`，让它们在干净 worktree 中重新生成依赖，而不是借用主目录里的 `node_modules`。
- [ ] **有哈希/大小/逐字节比较的项目必须有 `.gitattributes`**：为文本固定 LF 换行，并把二进制文件标为 `binary`。推荐至少包含：
  ```gitattributes
  * text=auto
  *.sh text eol=lf
  *.ps1 text eol=lf
  *.json text eol=lf
  *.md text eol=lf
  *.yml text eol=lf
  *.yaml text eol=lf
  *.png binary
  *.jpg binary
  *.jpeg binary
  *.gif binary
  *.webp binary
  *.pdf binary
  *.zip binary
  *.woff binary
  *.woff2 binary
  ```
  项目实际参与哈希校验的后缀（如 `*.csv`、`*.txt`、`*.xml`、源码后缀）也要显式加上 `text eol=lf`。补加后先运行 `git add --renormalize .` 再提交，确保索引里存的是 LF。
- [ ] **验证不得改动受版本控制的文件**：验证脚本结束时会检查 `git status --porcelain`，若测试/构建改写了已跟踪文件会判定失败；这类产物应输出到临时目录或明确忽略的目录。
- [ ] **Windows 上必须用干净 worktree 专门复验一次**：在 Windows 上至少完整跑一遍 `verify-committed.ps1`（或 Git Bash 下的 `verify-committed.sh`），确认在干净检出中全部验证命令通过；不能只在主目录跑完测试就宣布完成。
- [ ] **临时目录自动清理**：验收脚本自己创建的临时 worktree 无论成功还是失败都要删除干净（`verify-committed.*` 已内置清理逻辑）。

## 自查命令

```powershell
# 查看受版本控制文件在索引/工作区中的换行状态（应为 i/lf w/lf，且不应出现 i/crlf）
git ls-files --eol

# 查看忽略规则会排除哪些目录，验证命令不能依赖它们
git status --ignored --short
```

```bash
# Linux/macOS/Git Bash 同上
git ls-files --eol
git status --ignored --short
```

## 通用修法（不针对某个具体项目）

1. 把「验证命令假定某个被忽略目录已存在」改为「脚本/测试自己创建临时目录」，例如 Node.js 用 `fs.mkdtempSync(path.join(os.tmpdir(), 'project-'))`，Python 用 `tempfile.TemporaryDirectory()`，结束后自动删除。
2. 在项目根目录维护 `.gitattributes`，固定文本换行、标记二进制文件；`project-init` 初始化时会在缺少 `.gitattributes` 时生成一份通用默认内容，已有项目需人工核对补齐。
3. 每次交付前用干净快照验收脚本复验，而不是只看主目录的运行结果。