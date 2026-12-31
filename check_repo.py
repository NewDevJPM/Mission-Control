#!/usr/bin/env python3
"""Elite-repo rubric check (stdlib only, Python 3.8+).

Usage:
    python check_repo.py <repo-path> [--legacy] [--json] [--today YYYY-MM-DD]
    python check_repo.py --remote owner/repo [--remote-full] [--legacy] [--json]

Local mode reads the checkout; if it is a git repo, tracked files only are
scanned for secrets (every tracked plain-text file, dummy fixtures exempted at
match level) and the last commit date decides legacy status.
Remote mode uses the `gh` CLI (authenticated) to read repo metadata, the tree,
and README.md / AGENTS.md / STATUS.md / docs index. Secret-scan scope in remote
mode: full tree when it has <= 60 plain-text files (or with --remote-full),
otherwise docs + placeholder-path text files when those are <= 200, otherwise
base docs only; the chosen scope is reported in secret_scan. It never prints
secret values: a finding names the file and the pattern only.

Exit code: 0 when every applicable check passes, 1 otherwise.
"""
import argparse
import datetime as _dt
import hashlib
import json
import os
import re
import subprocess
import sys

RUBRIC_VERSION = "0.2"

TEXT_EXT = {
    ".md", ".txt", ".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".json",
    ".yml", ".yaml", ".toml", ".sh", ".ps1", ".bat", ".cmd", ".html", ".css",
    ".sql", ".env", ".example", ".cfg", ".ini", ".conf", ".xml", ".rs", ".go",
    ".swift", ".kt", ".java", ".rb", ".php", ".c", ".h", ".cpp", ".hpp", ".ino",
}
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "dist", "build", "__pycache__",
             ".next", ".nuxt", "coverage", ".turbo", ".cache", "vendor"}
SKIP_FILES = {"package-lock.json", "pnpm-lock.yaml", "yarn.lock", "uv.lock",
              "Cargo.lock", "poetry.lock", "composer.lock", "THIRD_PARTY.md.bak"}
LOCK_OR_MIN = re.compile(r"(?:\.min\.(?:js|css)|-lock\.json|\.lock|\.map|\.png|\.jpe?g|\.gif|\.webp|\.ico|\.pdf|\.zip|\.mov|\.mp4|\.wav|\.svg|\.woff2?|\.ttf|\.eot)$", re.I)

SECRET_PATTERNS = [
    ("private-key-block", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP |ENCRYPTED )?PRIVATE KEY-----\s+[A-Za-z0-9+/=]{40,}")),
    ("stripe-live-secret", re.compile(r"\bsk_live_[0-9A-Za-z]{10,}")),
    ("stripe-live-restricted", re.compile(r"\brk_live_[0-9A-Za-z]{10,}")),
    ("github-token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[0-9A-Za-z]{20,}\b|\bgithub_pat_[0-9A-Za-z_]{20,}\b")),
    ("aws-access-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("slack-token", re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{10,}")),
    ("google-api-key", re.compile(r"\bAIza[0-9A-Za-z\-_]{30,}")),
    ("openai-key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{32,}\b")),
    ("anthropic-key", re.compile(r"\bsk-ant-[A-Za-z0-9\-_]{20,}")),
    ("openrouter-key", re.compile(r"\bsk-or-v1-[0-9a-f]{32,}")),
    ("db-url-with-password", re.compile(r"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?)://[^\s:/@'\"]+:[^\s@'\"]+@")),
    ("ssg-access-code", re.compile(r"\bAccess code:\s*[A-Z2-9]{4}(?:-[A-Z2-9]{4}){4}\b")),
    ("hex-pepper-64", re.compile(r"(?i)\b(?:pepper|signing[_ -]?secret|access[_ -]?token|access[_ -]?code|api[_ -]?key|secret|password|salt)\b[^\n:=]{0,40}[:=]\s*['\"]?[0-9a-f]{64}\b")),
]
# Cheap literal prefilter per pattern: skip the regex when no hint appears in the
# lowercased content. Keeps the full-tree local scan fast on large repos.
PATTERN_HINTS = {
    "private-key-block": ("private key-----",),
    "stripe-live-secret": ("sk_live_",),
    "stripe-live-restricted": ("rk_live_",),
    "github-token": ("ghp_", "gho_", "ghu_", "ghs_", "ghr_", "github_pat_"),
    "aws-access-key": ("akia",),
    "slack-token": ("xox",),
    "google-api-key": ("aiza",),
    "openai-key": ("sk-",),
    "anthropic-key": ("sk-ant-",),
    "openrouter-key": ("sk-or-v1-",),
    "db-url-with-password": ("://",),
    "ssg-access-code": ("access code:",),
    "hex-pepper-64": ("pepper", "secret", "token", "password", "salt", "api_key", "api-key", "apikey", "signing"),
}
SECRET_FILE_RE = re.compile(r"(^|/)(?:\.env(?:\.[^/]+)?|id_rsa|id_ed25519|id_dsa|[^/]+\.(?:pem|p12|pfx|jks|keystore))$", re.I)
EXTRA_SECRET_FILE_RE = re.compile(r"(^|/)(?:\.secrets(?:/|$)|\.dev\.vars(?:\.[^/]+)?$|[^/]+-access\.txt$)", re.I)
SECRET_FILE_ALLOW_RE = re.compile(r"(?:\.example|\.sample|\.template|\.dist|\.defaults?)$|(?:^|/)(?:\.env\.example|\.env\.sample|\.env\.template)$", re.I)
PLACEHOLDER_PATH_RE = re.compile(r"(?:^|/)(?:tests?|fixtures?|__tests__|e2e|examples?|samples?|mocks?|specs?)(?:/|$)|\.(?:test|spec)\.[a-z0-9]+$|\.(?:example|sample|template)$", re.I)
PLACEHOLDER_VALUE_RE = re.compile(r"(?:your[_-]|example|placeholder|changeme|xxxx+|dummy|fake|redacted|replace[_-]?me|<[^>]+>)", re.I)
# Exact dummy fixture values exempted per pattern at match level (no broad
# low-entropy alternations such as abcdef/1234567890).
DUMMY_DB_PASSWORDS = {
    "password", "pass", "passwd", "secret", "test", "dummy", "example", "changeme",
    "fake", "redacted", "nope", "synthetic", "unused", "postgres", "root", "user",
    "username", "xxx", "your_password", "your-password", "qa",
}
# Exact synthetic fixture values (SHA-256 of the matched value only; no raw
# values are stored here). Covers e.g. skydive-local tests/test_safety.py,
# which feeds a secret-shaped literal to its classifier on purpose.
FIXTURE_VALUE_SHA256 = {
    "09f1c5fc87eb1327ad65db49afd0bb88030d80d98cc1b83de340cf7dd1ebab75",
}
REMOTE_FULL_SCAN_THRESHOLD = 60
REMOTE_PLACEHOLDER_SCAN_THRESHOLD = 200


def is_secret_path(p):
    if SECRET_FILE_ALLOW_RE.search(p):
        return False
    return bool(SECRET_FILE_RE.search(p) or EXTRA_SECRET_FILE_RE.search(p))


def is_dummy_match(pattern_name, value):
    """Known dummy fixture values exempted at match level, per pattern."""
    if PLACEHOLDER_VALUE_RE.search(value):
        return True
    if hashlib.sha256(value.encode("utf-8", errors="ignore")).hexdigest() in FIXTURE_VALUE_SHA256:
        return True
    low = value.lower()
    if pattern_name == "db-url-with-password":
        m = re.search(r"://[^:/@]+:([^@]+)@", value)
        if not m:
            return False
        return m.group(1).lower() in DUMMY_DB_PASSWORDS
    if pattern_name == "slack-token":
        if any(w in low for w in ("test", "dummy", "fake", "example", "sample", "placeholder")):
            return True
        body = re.sub(r"^xox[baprs]-", "", low)
        return body.isdigit() and len(body) <= 12
    return False


def scan_text_for_secrets(content, label, findings):
    """Check every match of every pattern; skip dummy fixture matches only."""
    low = content.lower()
    for pname, rx in SECRET_PATTERNS:
        hints = PATTERN_HINTS.get(pname)
        if hints and not any(h in low for h in hints):
            continue
        for m in rx.finditer(content):
            if not is_dummy_match(pname, m.group(0)):
                findings.append("%s (pattern: %s)" % (label, pname))
                return

ENV_FILES = [
    ".env.example", ".env.sample", ".env.template", "env.example", "env.sample",
    "config.example", "config.example.json", "config.example.yml", "config.example.yaml",
    "config.example.toml", "config.example.md", "docs/env.md", "docs/CONFIG.md",
    "docs/config.md", "docs/configuration.md", "docs/config-manifest.md",
    "docs/ENV.md", "docs/ENVIRONMENT.md",
]
DOCS_INDEX_FILES = ["docs/README.md", "docs/index.md", "docs/INDEX.md", "docs/00-index.md", "DOCS.md", "docs/Home.md"]
CHECK_SCRIPT_RE = re.compile(
    r"^(?:(?:scripts|bin)/)?(?:check|verify|validate|run[-_]?(?:checks?|tests?))(?:[-_][a-z0-9]+)*\.(?:sh|bash|py|ps1|mjs|js|ts|cmd)$",
    re.I,
)

CMD_TOKEN_RE = re.compile(r"(?i)\b(?:npm|pnpm|yarn|bun|npx|node|python3?|pip3?|uv|poetry|pytest|cargo|go|make|docker|bash|sh|deno|flutter|dotnet|gh|check_repo\.py)\b")
VERIFY_CMD_RE = re.compile(
    r"(?i)(?:npm\s+(?:run\s+)?(?:test|check|typecheck|verify|lint)|pnpm\s+(?:run\s+)?(?:test|check|typecheck|verify|lint)|"
    r"yarn\s+(?:test|check|verify)|bun\s+(?:test|run\s+check)|pytest|python3?\s+-m\s+(?:unittest|pytest)|"
    r"make\s+(?:test|check|verify)|cargo\s+test|go\s+test|bash\s+scripts/|scripts/(?:check|verify)|check_repo\.py|"
    r"\.venv/bin/python\s+-m\s+unittest)"
)
GENERIC_TEST_RE = re.compile(r"(?i)(?:python3?\s+-m\s+unittest\s+\S+|python3?\s+\S*test\S*\.py|node\s+\S*test\S*)")


def read_text(path, max_bytes=400_000):
    try:
        with open(path, "rb") as fh:
            data = fh.read(max_bytes)
        return data.decode("utf-8", errors="replace")
    except OSError:
        return ""


def load_gitignore_patterns(root):
    text = read_text(os.path.join(root, ".gitignore")) if root else ""
    pats = []
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            pats.append(line)
    return pats


def is_plain_text_file(path):
    base = os.path.basename(path)
    if base in SKIP_FILES or LOCK_OR_MIN.search(base):
        return False
    ext = os.path.splitext(base)[1].lower()
    return ext in TEXT_EXT or base.startswith(".env")


def collect_files_local(root, tracked_only=True):
    """Return list of root-relative POSIX paths."""
    if tracked_only:
        try:
            out = subprocess.run(
                ["git", "-C", root, "ls-files", "-z"],
                capture_output=True, timeout=60,
            )
            if out.returncode == 0 and out.stdout:
                return [p.decode("utf-8", errors="replace") for p in out.stdout.split(b"\0") if p]
        except (OSError, subprocess.SubprocessError):
            pass
    files = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            rel = os.path.relpath(os.path.join(dirpath, name), root).replace("\\", "/")
            files.append(rel)
    return files


def local_last_commit_date(root):
    try:
        out = subprocess.run(
            ["git", "-C", root, "log", "-1", "--format=%cI"],
            capture_output=True, timeout=30,
        )
        if out.returncode == 0:
            raw = out.stdout.decode("utf-8", errors="replace").strip()
            if raw:
                return _dt.datetime.fromisoformat(raw.replace("Z", "+00:00")).date()
    except (OSError, subprocess.SubprocessError, ValueError):
        pass
    return None


def gh_api(endpoint, raw=False):
    cmd = ["gh", "api"]
    if raw:
        cmd += ["-H", "Accept: application/vnd.github.raw"]
    cmd.append(endpoint)
    try:
        out = subprocess.run(cmd, capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as exc:
        return None, "gh not available: %s" % exc
    if out.returncode != 0:
        msg = out.stderr.decode("utf-8", errors="replace").strip().splitlines()
        return None, msg[0] if msg else "gh api failed"
    if raw:
        return out.stdout.decode("utf-8", errors="replace"), None
    try:
        return json.loads(out.stdout.decode("utf-8", errors="replace")), None
    except ValueError:
        return None, "invalid JSON from gh api"


class RepoView:
    """Uniform read access over a local checkout or a GitHub repo via gh."""

    def __init__(self, local_root=None, remote=None, today=None):
        self.local_root = local_root
        self.remote = remote
        self.today = today or _dt.date.today()
        self.meta = {}
        self.tree = []
        self._content_cache = {}
        self.commit = None
        self.legacy = False
        self.last_activity = None
        self.error = None
        self.remote_full = False
        self.secret_scan = None
        if local_root:
            self.mode = "local"
            self.name = os.path.basename(os.path.normpath(local_root))
            self.commit = self._git("rev-parse", "HEAD")
            lcd = local_last_commit_date(local_root)
            if lcd:
                self.last_activity = lcd
                self.legacy = (self.today - lcd).days > 365
            self.tree = collect_files_local(local_root, tracked_only=True)
        else:
            self.mode = "remote"
            self.name = remote.split("/", 1)[1] if "/" in remote else remote
            info, err = gh_api("repos/%s" % remote)
            if err:
                self.error = err
                return
            self.meta = info
            branch = info.get("default_branch") or "main"
            self.commit = branch
            pushed = info.get("pushedAt") or info.get("pushed_at")
            if pushed:
                try:
                    self.last_activity = _dt.date.fromisoformat(pushed[:10])
                except ValueError:
                    self.last_activity = None
            if info.get("archived"):
                self.legacy = True
            if self.last_activity and (self.today - self.last_activity).days > 365:
                self.legacy = True
            tree, err = gh_api("repos/%s/git/trees/%s?recursive=1" % (remote, branch))
            if err:
                # empty repo or no branch yet
                self.tree = []
            else:
                self.tree = [n.get("path", "") for n in tree.get("tree", []) if n.get("type") == "blob"]

    def _git(self, *args):
        try:
            out = subprocess.run(["git", "-C", self.local_root, *args], capture_output=True, timeout=30)
            if out.returncode == 0:
                return out.stdout.decode("utf-8", errors="replace").strip()
        except (OSError, subprocess.SubprocessError):
            pass
        return ""

    def exists(self, rel):
        if self.local_root:
            return os.path.isfile(os.path.join(self.local_root, rel.replace("/", os.sep)))
        return rel in self.tree

    def has_prefix(self, prefix):
        prefix = prefix.rstrip("/") + "/"
        return any(p.startswith(prefix) for p in self.tree)

    def matching(self, regex):
        rx = re.compile(regex)
        return [p for p in self.tree if rx.search(p)]

    def text(self, rel, max_bytes=400_000):
        if rel in self._content_cache:
            return self._content_cache[rel]
        content = ""
        if self.local_root:
            p = os.path.join(self.local_root, rel.replace("/", os.sep))
            if os.path.isfile(p):
                content = read_text(p, max_bytes=max_bytes)
        else:
            branch = self.meta.get("default_branch") or "main"
            raw, err = gh_api("repos/%s/contents/%s?ref=%s" % (self.remote, rel.replace(" ", "%20"), branch), raw=True)
            if not err:
                content = raw[:max_bytes]
        self._content_cache[rel] = content
        return content

    def read_tree_text(self, rel, max_bytes=200_000):
        if not self.local_root:
            return ""
        p = os.path.join(self.local_root, rel.replace("/", os.sep))
        return read_text(p, max_bytes=max_bytes)


def code_fences(text):
    return re.findall(r"```[^\n]*\n(.*?)```", text, flags=re.S)


def headings(text):
    return [l.strip() for l in text.splitlines() if re.match(r"^\s{0,3}#{1,3}\s+\S", l)]


def has_heading_or_label(text, words_regex):
    rx = re.compile(words_regex, re.I)
    for line in text.splitlines():
        s = line.strip()
        if re.match(r"^#{1,3}\s+", s) and rx.search(s):
            return True
        if re.match(r"^\*\*[^*]{1,60}\*\*\s*:?$", s) and rx.search(s):
            return True
    return False


def check_readme(view):
    out = []
    readme = view.text("README.md")
    n = len(readme)
    out.append(("readme.exists", "README section: what it is",
                n >= 300, "README.md present, %d chars" % n if n else "README.md missing"))
    first = "\n".join(l for l in readme.splitlines()[:40] if not l.lstrip().startswith("#"))
    has_h1 = bool(re.search(r"(?m)^#\s+\S", readme))
    out.append(("readme.what", "README section: what it is and who it is for",
                bool(has_h1 and len(re.sub(r"\s+", " ", first).strip()) >= 40),
                "H1 and opening description present" if has_h1 and len(first.strip()) >= 40 else "missing H1 or opening description"))
    status_ok = bool(re.search(r"(?im)^#{1,3}\s+.*\bstatus\b|\*\*status\b|\bstatus\s*[:—-]\s*\S", readme))
    out.append(("readme.status", "status today in one sentence", status_ok,
                "status stated" if status_ok else "no status line/section"))
    run_ok = False
    for fence in code_fences(readme):
        for line in fence.splitlines():
            s = line.strip()
            if s and not s.startswith("#") and CMD_TOKEN_RE.search(s):
                run_ok = True
                break
        if run_ok:
            break
    out.append(("readme.run", "how to run/verify in a code block", run_ok,
                "runnable command in fenced code block" if run_ok else "no runnable command in a code block"))
    next_ok = bool(re.search(r"(?i)(AGENTS\.md|STATUS\.md|docs/|read next|where to read|go next|next steps?|see docs)", readme))
    out.append(("readme.next", "where to read next", next_ok,
                "points to docs/AGENTS/STATUS" if next_ok else "no pointer to deeper docs"))
    return out


def check_agents(view):
    out = []
    agents = view.text("AGENTS.md")
    n = len(agents)
    out.append(("agents.exists", "AGENTS.md router exists", n >= 400,
                "AGENTS.md present, %d chars" % n if n else "AGENTS.md missing"))
    limits_ok = has_heading_or_label(agents, r"\b(limits?|rules|boundaries|guardrails|constraints|never|do not)\b") or len(re.findall(r"(?i)\bnever\b", agents)) >= 3
    out.append(("agents.limits", "hard limits section", limits_ok,
                "limits/rules stated" if limits_ok else "no hard-limits section"))
    path_refs = len(re.findall(r"`[A-Za-z0-9_./-]+/[A-Za-z0-9_./-]+`|docs/[A-Za-z0-9_.-]+", agents))
    where_ok = has_heading_or_label(agents, r"(where things live|where things are|layout|structure|repo map|repository map|file map|what lives where|directory)") or path_refs >= 5
    out.append(("agents.where", "where things live (routes to paths)", where_ok,
                "%d path references" % path_refs if where_ok else "no layout/where section or fewer than 5 path refs"))
    checks_ok = bool(re.search(r"(?im)^#{1,3}\s+.*(check|test|verif|command)", agents)) and bool(re.search(r"(?i)(npm |pnpm |python|pytest|make |cargo |go test|node |scripts/)", agents))
    out.append(("agents.checks", "rule-to-command checks", checks_ok,
                "checks section with commands" if checks_ok else "no rule-to-command checks section"))
    pitfalls_ok = has_heading_or_label(agents, r"(pitfall|gotcha|trap|caveat|danger|watch out|why\b)") or bool(re.search(r"(?i)pitfall", agents))
    out.append(("agents.pitfalls", "pitfalls with reasons", pitfalls_ok,
                "pitfalls section present" if pitfalls_ok else "no pitfalls section"))
    skills_ok = bool(re.search(r"(?i)(\.cursor/skills|SKILL\.md|\bskills?\b)", agents))
    out.append(("agents.skills", "skills to open", skills_ok,
                "skills referenced" if skills_ok else "no skills section"))
    return out


def check_status(view):
    out = []
    status = view.text("STATUS.md")
    n = len(status)
    out.append(("status.exists", "STATUS.md living file exists", n >= 200,
                "STATUS.md present, %d chars" % n if n else "STATUS.md missing"))
    def _has_section(word):
        return bool(re.search(r"(?im)^(?:#{1,3}\s+|\*\*)\s*(?:\d+\.?\s*)?" + word + r"\b", status))
    sections_ok = all(_has_section(w) for w in ("now", "next", "blocked", "log"))
    missing = [w.capitalize() for w in ("now", "next", "blocked", "log") if not _has_section(w)]
    out.append(("status.sections", "sections Now / Next / Blocked / Log", sections_ok,
                "all four sections present" if sections_ok else "missing: %s" % ", ".join(missing)))
    append_ok = bool(re.search(r"(?i)(append[- ]only|never rewrite|do not rewrite|never delete|never edit (?:history|previous|prior|the log)|append new|append,? never|never overwrite|append-only)", status))
    out.append(("status.append_rule", "explicit append-only rule", append_ok,
                "append-only rule stated" if append_ok else "no append-only instruction"))
    read_first = bool(re.search(r"(?i)(read (?:this|it|status(?:\.md)?)[^.\n]{0,30}first|read this file first|read first|first thing)", status))
    on_exit = bool(re.search(r"(?i)(on exit|before you (?:finish|leave|exit)|when you (?:finish|are done|exit)|after your work|at the end of (?:every|each|your) (?:session|work)|before finishing|before you hand off)", status))
    rf_ok = read_first and on_exit
    detail = "read-first + append-on-exit instructions present" if rf_ok else "missing: %s" % ", ".join(
        x for x, ok in (("read first", read_first), ("append on exit", on_exit)) if not ok)
    out.append(("status.read_first", "next agent told to read first and append on exit", rf_ok, detail))
    log_ok = bool(re.search(r"(?m)^\s*[-*]\s*\[?20\d{2}-\d{2}-\d{2}|\b20\d{2}-\d{2}-\d{2}\b", status))
    out.append(("status.log_entry", "dated Log entry exists", log_ok,
                "dated log entry present" if log_ok else "no dated log entry"))
    return out


def check_support(view):
    out = []
    idx = None
    for rel in DOCS_INDEX_FILES:
        if view.exists(rel) and len(view.text(rel)) >= 80:
            idx = rel
            break
    out.append(("docs.index", "docs index exists", bool(idx),
                "index: %s" % idx if idx else "no docs/README.md, docs/index.md or DOCS.md"))
    envf = next((rel for rel in ENV_FILES if view.exists(rel)), None)
    out.append(("env.example", "env example or config manifest (no secrets)", bool(envf),
                "config manifest: %s" % envf if envf else "no .env.example / config manifest"))
    text_all = view.text("README.md") + "\n" + view.text("AGENTS.md")
    verify_ok = bool(VERIFY_CMD_RE.search(text_all) or GENERIC_TEST_RE.search(text_all))
    out.append(("verify.command", "verify/test command documented", verify_ok,
                "verify command documented" if verify_ok else "no verify/test command in README or AGENTS"))
    ci_files = [p for p in view.tree if p.startswith(".github/workflows/") and re.search(r"\.ya?ml$", p, re.I)]
    check_scripts = [p for p in view.tree if CHECK_SCRIPT_RE.search(p)]
    makefile = view.exists("Makefile") and bool(re.search(r"(?m)^(check|test|verify)\s*:", view.text("Makefile")))
    pkg_check = False
    if view.exists("package.json"):
        try:
            pkg = json.loads(view.text("package.json") or "{}")
            pkg_check = any(k in (pkg.get("scripts") or {}) for k in ("check", "test", "verify", "lint"))
        except ValueError:
            pkg_check = False
    ci_ok = bool(ci_files or check_scripts or makefile or pkg_check)
    if ci_files:
        detail = "CI workflow(s): %s" % ", ".join(ci_files[:3])
    elif check_scripts:
        detail = "check script: %s" % check_scripts[0]
    elif makefile:
        detail = "Makefile check/test target"
    elif pkg_check:
        detail = "package.json check/test script"
    else:
        detail = "no CI workflow or check script"
    out.append(("ci.or_check", "CI workflow or check script exists", ci_ok, detail))
    # secrets hygiene
    findings = []
    for p in view.tree:
        if is_secret_path(p):
            findings.append("%s (secret-named file: %s)" % (p, os.path.basename(p.rstrip("/"))))
    text_files = [p for p in view.tree if is_plain_text_file(p)]
    if view.local_root:
        scope_mode = "full"
        scan_paths = list(text_files)
        for p in scan_paths:
            content = view.read_tree_text(p, max_bytes=200_000)
            if content:
                scan_text_for_secrets(content, p, findings)
    else:
        if view.remote_full:
            scope_mode = "full (--remote-full)"
            scan_paths = list(text_files)
        elif len(text_files) <= REMOTE_FULL_SCAN_THRESHOLD:
            scope_mode = "full (small repo, <= %d text files)" % REMOTE_FULL_SCAN_THRESHOLD
            scan_paths = list(text_files)
        else:
            placeholder_paths = [p for p in text_files if PLACEHOLDER_PATH_RE.search(p)]
            base_docs = ["README.md", "AGENTS.md", "STATUS.md"] + DOCS_INDEX_FILES + ENV_FILES
            if len(placeholder_paths) <= REMOTE_PLACEHOLDER_SCAN_THRESHOLD:
                scope_mode = "docs+placeholder"
                scan_paths = [p for p in dict.fromkeys(base_docs + placeholder_paths) if p in view.tree]
            else:
                scope_mode = "docs-only (large repo: %d text files, %d placeholder-path files; use local check or --remote-full)" % (
                    len(text_files), len(placeholder_paths))
                scan_paths = [p for p in dict.fromkeys(base_docs) if p in view.tree]
        for p in scan_paths:
            content = view.text(p)
            if content:
                scan_text_for_secrets(content, p, findings)
    view.secret_scan = {
        "mode": scope_mode,
        "files_scanned": len(scan_paths),
        "files_total_text": len(text_files),
    }
    sec_ok = not findings
    if sec_ok:
        detail = "no secret files or patterns found (scan: %s, %d/%d text files)" % (
            scope_mode, len(scan_paths), len(text_files))
    else:
        detail = "findings: " + "; ".join(findings[:5])
    out.append(("secrets.hygiene", "no secrets committed", sec_ok, detail))
    return out


def check_meta(view):
    if view.local_root:
        return [
            ("meta.description", "GitHub description accurate", None, "SKIP: local mode; use --remote owner/repo"),
            ("meta.topics", "GitHub topics set (>= 2)", None, "SKIP: local mode; use --remote owner/repo"),
        ]
    desc = (view.meta.get("description") or "").strip()
    desc_ok = len(desc) >= 20 and desc.lower() != view.name.lower()
    out = [("meta.description", "GitHub description accurate", desc_ok,
            "description set" if desc_ok else ("missing description" if not desc else "description too thin or just the repo name"))]
    topics = view.meta.get("topics") or []
    if isinstance(view.meta.get("repositoryTopics"), list):
        topics = [t.get("name") if isinstance(t, dict) else t for t in topics] + [
            t.get("topic", {}).get("name") if isinstance(t, dict) else t for t in view.meta.get("repositoryTopics", [])]
        topics = [t for t in topics if t]
    topics_ok = len(set(topics)) >= 2
    out.append(("meta.topics", "GitHub topics set (>= 2)", topics_ok,
                "topics: %s" % ", ".join(sorted(set(topics))) if topics_ok else "no topics set"))
    return out


CORE_IDS = {
    "readme.exists", "readme.status", "readme.run",
    "agents.exists", "agents.limits", "agents.where", "agents.checks",
    "status.exists", "status.sections", "status.append_rule", "status.read_first", "status.log_entry",
    "verify.command", "secrets.hygiene",
}


def run_checks(args):
    today = _dt.date.fromisoformat(args.today) if args.today else _dt.date.today()
    if args.remote:
        view = RepoView(remote=args.remote, today=today)
    else:
        root = os.path.abspath(args.path)
        if not os.path.isdir(root):
            print("ERROR: not a directory: %s" % root, file=sys.stderr)
            return None
        view = RepoView(local_root=root, today=today)
    view.remote_full = bool(getattr(args, "remote_full", False))
    checks = []
    groups = [("README", check_readme), ("AGENTS", check_agents), ("STATUS", check_status),
              ("SUPPORT", check_support), ("META", check_meta)]
    for group, fn in groups:
        for cid, desc, ok, detail in fn(view):
            checks.append({"id": cid, "group": group, "description": desc,
                           "status": "SKIP" if ok is None else ("PASS" if ok else "FAIL"),
                           "detail": detail})
    passed = sum(1 for c in checks if c["status"] == "PASS")
    failed = sum(1 for c in checks if c["status"] == "FAIL")
    skipped = sum(1 for c in checks if c["status"] == "SKIP")
    applicable = passed + failed
    score = round(100.0 * passed / applicable) if applicable else 0
    legacy = bool(args.legacy or view.legacy)
    if legacy:
        level = "Legacy-archive"
    elif failed == 0:
        level = "Elite"
    else:
        core_ok = all(c["status"] == "PASS" for c in checks if c["id"] in CORE_IDS)
        level = "Applicable" if (core_ok and score >= 80) else "Needs work"
    result = {
        "rubric_version": RUBRIC_VERSION,
        "repo": view.name,
        "target": args.remote or os.path.abspath(args.path),
        "mode": view.mode,
        "checked_at": today.isoformat(),
        "head": view.commit or "",
        "last_activity": view.last_activity.isoformat() if view.last_activity else None,
        "legacy": legacy,
        "checks": checks,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "score": score,
        "level": level,
        "secret_scan": view.secret_scan,
        "error": view.error,
    }
    return result


def print_human(res):
    print("Repo: %s (%s)%s" % (res["repo"], res["mode"], (" head=" + res["head"]) if res["head"] and res["mode"] == "local" else ""))
    print("Last activity: %s  Legacy window: %s" % (res["last_activity"] or "unknown", "yes" if res["legacy"] else "no"))
    if res.get("secret_scan"):
        ss = res["secret_scan"]
        print("Secret scan: %s (%d/%d plain-text files)" % (ss["mode"], ss["files_scanned"], ss["files_total_text"]))
    if res.get("error"):
        print("ERROR: %s" % res["error"])
    for c in res["checks"]:
        print("[%s] %-18s %s%s" % (c["status"], c["id"], c["description"],
                                   ("" if c["status"] == "PASS" else " -- " + c["detail"])))
    print("SUMMARY: %d passed, %d failed, %d skipped | score %d%% | level %s" % (
        res["passed"], res["failed"], res["skipped"], res["score"], res["level"]))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Elite-repo rubric check (local path or --remote owner/repo)")
    ap.add_argument("path", nargs="?", help="path to the repo checkout")
    ap.add_argument("--remote", help="owner/repo to check through gh api")
    ap.add_argument("--remote-full", action="store_true",
                    help="remote mode: scan every tracked plain-text file for secrets (one API call per file; default scans docs + placeholder-path files, or the full tree when <= %d text files)" % REMOTE_FULL_SCAN_THRESHOLD)
    ap.add_argument("--legacy", action="store_true", help="force Legacy-archive level")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--today", help="override today's date (YYYY-MM-DD) for deterministic runs")
    args = ap.parse_args(argv)
    if not args.path and not args.remote:
        ap.error("pass a repo path or --remote owner/repo")
    res = run_checks(args)
    if res is None:
        return 2
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print_human(res)
    if res.get("error"):
        return 2
    return 0 if res["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
