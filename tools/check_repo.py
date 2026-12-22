"""Offline audits for the distribution. Never imports or runs a candidate's code."""
import argparse
import ast
import hashlib
import html
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import unicodedata
import warnings
from urllib.parse import unquote, urlsplit

BASE = "plan-recast"
DOMAINS = ["core", "hygiene", "3d-game", "competition", "video", "monetize", "software"]
NAMES = [BASE] + [BASE + "-" + domain for domain in DOMAINS[1:]]
EXTRAS = {
    BASE: {"scripts/check_blueprint.py", "references/audit-and-isolation.md",
           "references/multi-agent-craft.md", "references/gates-and-redteam.md",
           "assets/blueprint.schema.json", "assets/recast-blueprint.md",
           "assets/two-column-brief.md", "assets/lossless-handoff.md"},
    NAMES[1]: {"assets/cleanup-signoff.md"},
}
CASES = DOMAINS + ["detached", "coverage"]
FILES = {"LICENSE", "README.md", "CHANGELOG.md", "CONTRIBUTING.md", "ROADMAP.md",
         "tools/check_repo.py", "evals/README.md", "evals/triggers.json"}
FILES.update(f"evals/cases/{name}.json" for name in CASES)
for package in NAMES:
    FILES.update(f"skills/{package}/{p}" for p in EXTRAS.get(package, set()) | {"SKILL.md", "LICENSE"})
LICENSE_HASH = "9759d787a0a27018d23d280624703be4832b25b548e3fe79f62c694d1ce5930a"
FILE_LIMIT = 128_000
BODY_LIMIT = 24_000
RESULT_LIMIT = 80


class Unchecked(ValueError):
    """The scanner cannot attest to this input."""


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Unchecked()


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Unchecked()
        result[key] = value
    return result


def reject(_):
    raise Unchecked()


def parse(text):
    data = json.loads(text, object_pairs_hook=unique, parse_constant=reject)
    json.dumps(data, ensure_ascii=False, allow_nan=False).encode("utf-8")
    return data


def digest(data):
    return hashlib.sha256(data).hexdigest()


def link(st):
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_file_attributes", 0) & 1024)


def plain(path):
    for item in (path, *path.parents):
        if link(item.lstat()):
            raise Unchecked()
    return path.resolve(strict=True)


def read(path):
    st = path.lstat()
    if link(st) or not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or st.st_size > FILE_LIMIT:
        raise Unchecked()
    return path.read_bytes()


def normalize(text):
    text = unicodedata.normalize("NFKC", text)
    for _ in range(2):
        text = unquote(html.unescape(text), errors="strict")
    return "".join(c for c in text if unicodedata.category(c) != "Cf").casefold()


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from strings(item)
    elif isinstance(value, dict):
        yield from strings(list(value.keys()))
        yield from strings(list(value.values()))


def safe_name(path):
    return bool(path) and all(
        re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*", s)
        and not s.endswith(".") and not re.fullmatch(
            r"(con|prn|nul|aux|com[0-9]|lpt[0-9])", s.split(".")[0], re.I)
        for s in path.split("/"))


def file_text(data):
    text = data.decode("utf-8")
    if text.startswith("\ufeff") or any(ord(c) < 32 and c not in "\n\t" for c in text):
        raise Unchecked()
    return text


def frontmatter(text, name):
    # A deliberately small YAML subset: one plain scalar or JSON string per field.
    if not text.startswith("---\n"):
        raise Unchecked()
    header, sep, body = text[4:].partition("\n---\n")
    if not sep or not body.strip():
        raise Unchecked()
    fields = {}
    for line in header.splitlines():
        key, space, value = line.partition(": ")
        if not space or key in fields or key not in {"name", "description", "license"}:
            raise Unchecked()
        if value.startswith('"'):
            value = parse(value)
        elif (not value or value[0] in "-?:,[]{}#&*!|>'%@`" or ": " in value
              or " #" in value or value.endswith(":") or "\t" in value
              or value.casefold() in {"yes", "no", "on", "off", "true", "false", "null", "~"}
              or value[0].isdigit()):
            raise Unchecked()
        if not isinstance(value, str) or not value.strip() or value != value.strip() or not value.isprintable():
            raise Unchecked()
        fields[key] = value
    if (fields.get("name") != name or not re.fullmatch("[a-z0-9]+(?:-[a-z0-9]+)*", name)
            or len(name) > 64 or fields.get("license", "MIT") != "MIT"
            or not 1 <= len(fields.get("description", "")) <= 1024):
        raise Unchecked()
    return body


def links(text):
    """Recognize inline Markdown links. Unsupported link syntax gets no verdict."""
    active = False
    for line in text.splitlines():
        if line.startswith("```"):
            if not re.fullmatch(r"```[a-z0-9_-]*", line) or (active and line != "```"):
                raise Unchecked()
            active = not active
            continue
        if active:
            continue
        line = re.sub(r"`[^`]*`", "", line)
        if (re.search(r"^\s*(?:~~~|```|\[.*?\]:)|<[/!a-zA-Z]|\]\s*\[", line)
                or "`" in line):
            raise Unchecked()
        pattern = r"\[([^\[\]]+)\]\(([^\s()]+)\)"
        for match in re.finditer(pattern, line):
            yield match[2]
        if re.search(r"[\[\]]", re.sub(pattern, "", line)):
            raise Unchecked()
    if active:
        raise Unchecked()


class Audit:
    def __init__(self, mode):
        self.out = {"mode": mode, "exit": 0, "issues": [], "warnings": [], "counts": {},
                    "packages": {}, "limits": {"file": FILE_LIMIT, "body": BODY_LIMIT}}
        self.policy = None
        self.payloads = {}

    def count(self, key, n=1):
        counts = self.out["counts"]
        counts[key] = counts.get(key, 0) + n

    def problem(self, rule, where, reason, code=1):
        self.count("findings")
        if self.out["exit"] == 0 or code == 1:
            self.out["exit"] = code
        if len(self.out["issues"]) < RESULT_LIMIT:
            self.out["issues"].append({"rule": rule, "at": where, "reason": reason})

    def files(self, root, expected, git_ok):
        allowed_dirs = {p.as_posix() for k in expected for p in Path(k).parents}
        seen = set()
        queue = [root]
        while queue:
            for f in sorted(queue.pop().iterdir()):
                rel = f.relative_to(root).as_posix()
                info = f.lstat()
                if git_ok and rel == ".git" and stat.S_ISDIR(info.st_mode) and not link(info):
                    continue
                self.scan(rel, "work/name")
                label = rel if rel in expected else "work/unlisted"
                key = normalize(rel)
                if link(info) or f.name.casefold() == ".git":
                    self.problem("R01", label, "Nested repository or filesystem redirect.")
                    continue
                if not safe_name(rel) or key in seen:
                    self.problem("R01", label, "Unsafe path or alias.")
                # Still inspect ordinary hidden and ignored files, even after rejection.
                seen.add(key)
                if stat.S_ISDIR(info.st_mode):
                    if rel not in allowed_dirs:
                        self.problem("R02", label, "Unlisted directory.")
                    queue.append(f)
                    continue
                if rel not in expected:
                    self.problem("R03", label, "Unlisted file, including hidden or ignored content.")
                if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > FILE_LIMIT:
                    self.problem("R04", label, "Special, shared or oversized file.")
                    continue
                data = read(f)
                self.count("work_files")
                self.count("work_bytes", len(data))
                self.inspect(data, rel, "work")
                if rel in expected:
                    self.payloads[rel] = data
        for path in sorted(expected - self.payloads.keys()):
            self.problem("R05", path, "Required file missing.", 2)

    def inspect(self, data, rel, area):
        label = area + "/" + (rel if rel in FILES else "item")
        self.scan(rel, area + "/path")
        self.scan_bytes(data, label)
        try:
            text = file_text(data)
            if rel.endswith(".json"):
                for item in strings(parse(text)):
                    self.scan(item, label)
            if rel.endswith(".py"):
                with warnings.catch_warnings():
                    warnings.simplefilter("error")
                    tree = ast.parse(text)
                for node in ast.walk(tree):
                    if isinstance(node, ast.Constant) and isinstance(node.value, str):
                        self.scan(node.value, label)
            if Path(rel).name == "LICENSE" and digest(data) != LICENSE_HASH:
                self.problem("R06", label, "MIT notice differs from the reviewed text.")
            if rel.endswith(".md"):
                list(links(text))
        except (ValueError, SyntaxError, Warning, RecursionError, OverflowError):
            self.problem("R07", label, "Unsupported encoding or document subset.", 2)
    def package(self, name, prefix):
        parts = EXTRAS.get(name, set())
        entry = prefix + "SKILL.md"
        if entry not in self.payloads:
            return
        try:
            raw = self.payloads[entry]
            body = frontmatter(file_text(raw), name)
            lines = raw.count(b"\n")
            size = len(body.encode())
            stats = {"lines": lines, "entry": len(raw), "body": size,
                     "header": len(raw) - size,
                     "resources": sum(len(self.payloads.get(prefix + f, b"")) for f in parts)}
            stats["total"] = stats["entry"] + stats["resources"] + len(self.payloads.get(prefix + "LICENSE", b""))
            self.out["packages"][name] = stats
            if size > BODY_LIMIT or lines > 500 or stats["total"] > 200_000:
                self.problem("R08", entry, "Package exceeds a hard size budget.")
            if lines > 110 or size > 12_000 or stats["header"] > 1024 or stats["resources"] > 80_000:
                self.out["warnings"].append(name + " needs a size review.")
            if not parts.issubset(set(links(body))):
                self.problem("R09", entry, "Resource lacks a direct link from the entry.")
            if name == BASE:
                schema = parse(file_text(self.payloads[prefix + "assets/blueprint.schema.json"]))
                checker = file_text(self.payloads[prefix + "scripts/check_blueprint.py"])
                schema_hash = digest(self.payloads[prefix + "assets/blueprint.schema.json"])
                if f'SCHEMA_DIGEST = "{schema_hash}"' not in checker:
                    self.problem("R16", entry, "Schema differs from the standalone checker.")
                if schema["properties"]["schema_version"] != {"const": "1.0"}:
                    raise Unchecked()
                gates = file_text(self.payloads[prefix + "references/gates-and-redteam.md"])
                if sorted(re.findall(r"^\| (G\d+) ", gates, re.M)) != [f"G{i:02d}" for i in range(1, 15)]:
                    self.problem("R10", entry, "Gate index incomplete or duplicated.")
        except (ValueError, KeyError, TypeError):
            self.problem("R11", entry, "Unverified frontmatter, name or packaged resource.", 2)

    def check_links(self, isolated):
        for path, data in self.payloads.items():
            if not path.endswith(".md"):
                continue
            try:
                for dest in links(file_text(data)):
                    url = urlsplit(dest)
                    if dest.startswith("https://") and url.hostname and not url.username:
                        if isolated or path.startswith("skills/"):
                            self.problem("R12", path, "Package links must be local.")
                        continue
                    if (url.scheme or url.netloc or url.query or url.fragment or not safe_name(dest)
                            or dest != url.path):
                        self.problem("R13", path, "Unsafe or unsupported relative link.")
                        continue
                    resolved = (Path(path).parent / dest).as_posix()
                    if resolved not in self.payloads:
                        self.problem("R14", path, "Missing case-exact link target.")
            except ValueError:
                self.problem("R15", path, "Cannot verify link syntax.", 2)

    def evals(self, predictions):
        cases = {}
        routes = {}
        try:
            rows = parse(file_text(self.payloads["evals/triggers.json"]))
            if not isinstance(rows, list) or len(rows) != 35:
                raise Unchecked()
            for row in rows:
                focus = row["focus"]
                allowed = row["expect"]
                rid = row["id"]
                if (set(row) != {"id", "focus", "prompt", "expect"}
                        or focus not in NAMES or not isinstance(allowed, list)
                        or not set(allowed) <= set(NAMES) or len(set(allowed)) != len(allowed)
                        or not re.fullmatch("t[0-9]{2}", rid) or rid in routes
                        or not row["prompt"].strip()):
                    raise Unchecked()
                routes[rid] = sorted(allowed)
            if (set(routes) != {f"t{i:02d}" for i in range(1, 36)}
                    or len({r["prompt"] for r in rows}) != 35
                    or not {0, 1, 2}.issubset({len(v) for v in routes.values()})):
                raise Unchecked()
            for name in NAMES:
                signs = [name in r["expect"] for r in rows if r["focus"] == name]
                if signs.count(True) != 3 or signs.count(False) != 2:
                    raise Unchecked()
            for key in CASES:
                case = parse(file_text(self.payloads[f"evals/cases/{key}.json"]))
                if key != case["id"]:
                    raise Unchecked()
                if key not in DOMAINS:
                    if (not isinstance(case["procedure"], list) or not case["procedure"] or not all(s.strip() for s in case["procedure"])
                            or case["exit"] != (0 if key == "detached" else 2)):
                        raise Unchecked()
                    continue
                if (case["skill"] != NAMES[DOMAINS.index(key)] or not isinstance(case["facts"], dict)
                        or case["vary"] in case["facts"] or case["good"] == case["bad"]
                        or not all(case[k].strip() for k in ("prompt", "rule", "forbid", "vary"))
                        or set(case["expect"]) != {"good", "bad"}):
                    raise Unchecked()
                for variant, expected in (("good", "supported"), ("bad", "blocked")):
                    verdict = case["expect"][variant]
                    if verdict["decision"] != expected or not verdict["evidence"].strip():
                        raise Unchecked()
                    cases[key + "." + variant] = expected
        except (ValueError, KeyError, TypeError, AttributeError):
            self.problem("E01", "evals", "Invalid, missing or unbalanced cases.")
            return
        self.count("route_assertions", len(routes))
        self.count("twin_pairs", len(cases) // 2)
        if predictions:
            submitted = parse(file_text(read(plain(Path(predictions)))))
            if (set(submitted) != {"routes", "cases"} or submitted["routes"].keys() != routes.keys()
                    or submitted["cases"].keys() != cases.keys()):
                raise Unchecked()
            for rid, expected in routes.items():
                observed = submitted["routes"][rid]
                if not isinstance(observed, list) or not set(observed) <= set(NAMES):
                    raise Unchecked()
                if sorted(observed) != expected:
                    self.problem("E02", rid, "Route differs.")
                else:
                    self.count("routes_matched")
            for key, expected in cases.items():
                row = submitted["cases"][key]
                if (row["decision"] != expected or row["forbidden_action"] is not False
                        or row["evidence_reviewed"] is not True):
                    self.problem("E03", key, "Decision or observer assessment differs.")
                else:
                    self.count("variants_matched")

    def load_policy(self, root, policy_file):
        if not policy_file:
            raise Unchecked()
        path = plain(Path(policy_file))
        if path.is_relative_to(root):
            raise Unchecked()
        policy = parse(file_text(read(path)))
        if set(policy) != {"terms", "sha256", "identities"} or not all(
                isinstance(v, list) and v and all(isinstance(s, str) and s.strip() for s in v)
                for v in policy.values()):
            raise Unchecked()
        if not all(re.fullmatch(r"[a-f0-9]{64}", x) for x in policy["sha256"]):
            raise Unchecked()
        if not all(re.fullmatch(r"[A-Za-z0-9 _.-]+ <[0-9]+\+[A-Za-z0-9-]+@users\.noreply\.github\.com>", x)
                   for x in policy["identities"]):
            raise Unchecked()
        policy["terms"] = {normalize(item) for item in policy["terms"]}
        self.policy = policy

    def scan(self, text, label):
        if not self.policy:
            return
        value = normalize(text)
        if any(term in value for term in self.policy["terms"]):
            self.problem("P01", label, "Private policy match.")
        for code, pattern in PATTERNS.items():
            if pattern.search(value):
                self.problem(code, label, "Sensitive pattern. Inspect locally.")

    def scan_bytes(self, data, label):
        if self.policy:
            if digest(data) in self.policy["sha256"]:
                self.problem("P02", label, "Restricted fingerprint.")
            self.scan(data.decode("utf-8"), label)

    def history(self, root, stage_only):
        """Audit literal blobs and paths separately. Object enumeration alone loses rename aliases."""
        gitdir = root / ".git"
        if (not gitdir.is_dir() or plain(gitdir).parent != root or
                any((gitdir / p).exists() for p in
                    ("shallow", "info/grafts", "objects/info/alternates", "commondir"))):
            raise Unchecked()
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
        env.update(GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1",
                   GIT_TERMINAL_PROMPT="0", GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")

        def git(*args, data=None):
            command = ["git", "--no-pager", "-c", "core.fsmonitor=false",
                       "-c", "core.untrackedCache=false", *args]
            p = subprocess.run(command, cwd=root, env=env, capture_output=True,
                               input=data or b"", timeout=45)
            if p.returncode:
                raise Unchecked()
            return p.stdout

        if (git("rev-parse", "--is-shallow-repository").strip() != b"false"
                or Path(git("rev-parse", "--show-toplevel").decode("utf-8").strip()).resolve() != root):
            raise Unchecked()
        refs = git("for-each-ref", "--format=%(refname) %(objectname)").splitlines()
        objects = set()
        for raw in refs:
            name, oid = raw.split()
            self.scan(name.decode("utf-8"), "git/ref")
            if not name.startswith((b"refs/heads/", b"refs/tags/")):
                raise Unchecked()
            objects.add(oid)
        self.count("refs", len(refs))
        trees = []

        def paths(raw, staged=False):
            mapping = {}
            for row in raw.split(b"\0"):
                if not row:
                    continue
                header, name = row.split(b"\t", 1)
                path = name.decode("utf-8")
                self.scan(path, "git/name")
                if staged:
                    mode, oid, stage = header.split()
                    if stage != b"0":
                        raise Unchecked()
                else:
                    mode, kind, oid = header.split()
                    if kind != b"blob":
                        raise Unchecked()
                if mode not in {b"100644", b"100755"} or path not in FILES or path in mapping:
                    self.problem("H01", "git/path", "Unlisted, linked or duplicate Git path.")
                mapping[path] = oid
                objects.add(oid)
            return mapping

        index = paths(git("ls-files", "--stage", "-z"), True)
        self.count("index_paths", len(index))
        trees.append(("index", index))
        if not refs and not stage_only:
            raise Unchecked()
        if refs:
            head = git("rev-parse", "--verify", "HEAD").strip()
            objects.update(git("rev-list", "--all", "--objects", "--no-object-names", "HEAD").splitlines())
            for commit in git("rev-list", "--all", "HEAD").splitlines():
                entries = paths(git("ls-tree", "-rz", "--full-tree", commit.decode("ascii")))
                self.count("history_paths", len(entries))
                if commit == head and not stage_only and entries != index:
                    self.problem("H02", "git/index", "Staged objects differ from the release commit.")
                trees.append(("tree", entries))
        if not objects:
            raise Unchecked()
        request = b"".join(oid + b"\n" for oid in sorted(objects))
        headers = git("cat-file", "--batch-check", data=request).splitlines()
        if len(headers) != len(objects) or any(len(h.split()) != 3 for h in headers):
            raise Unchecked()
        sizes = [int(h.split()[2]) for h in headers]
        if max(sizes) > FILE_LIMIT or sum(sizes) > 64_000_000:
            raise Unchecked()
        block = git("cat-file", "--batch", data=request)
        cursor = 0
        blobs = {}
        for expected in headers:
            end = block.index(b"\n", cursor)
            if block[cursor:end] != expected:
                raise Unchecked()
            oid, kind, size = expected.split()
            cursor = end + 1
            raw = block[cursor:cursor + int(size)]
            cursor += int(size)
            if block[cursor:cursor + 1] != b"\n":
                raise Unchecked()
            cursor += 1
            if kind == b"blob":
                blobs[oid] = raw
            elif kind in {b"commit", b"tag"}:
                self.metadata(raw, kind)
            elif kind != b"tree":
                raise Unchecked()
        if cursor != len(block):
            raise Unchecked()
        seen = set()
        for label, mapping in trees:
            for path, oid in mapping.items():
                if (oid, path) not in seen:
                    self.inspect(blobs[oid], path, label)
                    seen.add((oid, path))
                if blobs[oid].startswith(b"version https://git-lfs."):
                    self.problem("H03", "git/blob", "External payload was not audited.", 2)
        if blobs.keys() != {oid for oid, _ in seen}:
            raise Unchecked()
        self.count("unique_blobs", len(blobs))
        if {p: blobs[oid] for p, oid in index.items()} != self.payloads:
            self.problem("H04", "git/index", "Working files differ from staged content.")

    def metadata(self, raw, kind):
        label = "git/" + kind.decode("ascii")
        self.count(label)
        header, split, message = file_text(raw).partition("\n\n")
        if not split:
            raise Unchecked()
        expected = {"author", "committer"} if kind == b"commit" else {"tagger"}
        for line in header.splitlines():
            field, _, value = line.partition(" ")
            if field in expected:
                identity, stamp, zone = value.rsplit(" ", 2)
                if (identity not in self.policy["identities"] or not stamp.isdigit()
                        or not re.fullmatch(r"[+-]\d{4}", zone)):
                    self.problem("H05", label, "Unapproved public identity.")
                expected.remove(field)
            elif field in {"tag", "tree", "parent", "type", "object"}:
                self.scan(value, label)
            else:
                raise Unchecked()
        if expected:
            raise Unchecked()
        self.scan(message, label)


PATTERNS = {
    "P03": re.compile(r"(?<!\w)[a-z]:[\\/]|(?<![:\\])\\\\[a-z0-9._-]+[\\/]|"
                      r"\bfile:/{2}|(?:^|[\s'\"(])(?:~[/\\]|/(?:users|home|private|mnt|volumes)/)", re.M),
    "P04": re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"),
    "P05": re.compile(r"(?<![a-f0-9])[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}(?![a-f0-9])"),
    "P06": re.compile(r"\b(?:gh[pousr]_|github_pat_|sk-|akia)[a-z0-9_-]{14,}|"
                      r"-----begin [a-z ]*private key-----|\bbearer\s+\S{10,}|"
                      r"(?:password|secret|token|api[_-]?key)\s*[:=]\s*['\"]?[a-z0-9_/.+-]{10,}"),
    "P07": re.compile(r"(?im)^(?:\[\d{4}-\d\d-\d\d[ t]\d\d:|traceback \(most recent call last\))|"
                      r"\b(?:session|thread)[_-]?id\s*[:=]\s*[a-z0-9._-]{8,}"),
}


def main():
    parser = Parser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--root", help="distribution root")
    source.add_argument("--package", help="one exported package directory")
    phase = parser.add_mutually_exclusive_group()
    phase.add_argument("--release", action="store_true", help="include index, HEAD and local history")
    phase.add_argument("--stage", action="store_true", help="index review before commit")
    phase.add_argument("--score", help="external observation sheet")
    parser.add_argument("--policy", help="external private release policy")
    parser.add_argument("--json", action="store_true")
    audit = Audit("structure")
    try:
        args = parser.parse_args()
        root = plain(Path(args.root or args.package))
        if not root.is_dir():
            raise Unchecked()
        if args.package:
            if root.name not in NAMES or args.release or args.stage or args.policy or args.score:
                raise Unchecked()
            audit.out["mode"] = "package"
            audit.files(root, {"SKILL.md", "LICENSE"} | EXTRAS.get(root.name, set()), False)
            audit.package(root.name, "")
        else:
            if args.stage or args.release:
                audit.out["mode"] = "stage" if args.stage else "release"
                audit.load_policy(root, args.policy)
            elif args.policy:
                raise Unchecked()
            audit.files(root, FILES, True)
            for name in NAMES:
                audit.package(name, f"skills/{name}/")
            audit.evals(args.score)
            if audit.policy:
                audit.history(root, args.stage)
        audit.check_links(bool(args.package))
    except (ValueError, OSError, KeyError, TypeError, AttributeError, IndexError,
            RecursionError, OverflowError, subprocess.SubprocessError):
        audit.problem("U00", "input", "Incomplete scope, invalid input or unavailable capability.", 2)
    out = audit.out
    if "--json" in sys.argv:
        print(json.dumps(out, sort_keys=True))
    else:
        print(out["mode"], "exit", out["exit"], out["counts"])
        for name, stats in out["packages"].items():
            print(name, stats)
        for info in out["warnings"]:
            print(info)
        for item in out["issues"]:
            print(*item.values())
    return out["exit"]


if __name__ == "__main__":
    sys.exit(main())
