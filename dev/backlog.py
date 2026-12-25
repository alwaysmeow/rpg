"""Repository backlog. Run from the repository root with Python 3.11."""

import argparse
import fcntl
import json
import os
import re
import tempfile
import tomllib
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TYPES = "feature bug refactor investigation test docs tooling".split()
ROLES = "owner orchestrator analyst project_lead developer reviewer".split()
KINDS = "question answer proposal discussion decision finding progress handoff resolution reopen".split()
STATES = "draft ready in_progress review blocked done cancelled".split()
LIVE = {"in_progress", "review"}
HEADER = re.compile(r"### (C-\d{3,}) \| (\w+) \| (\w+) \| (\S+)")
BODY = """# Description

{description}

## Acceptance criteria

{criteria}

## Technical notes

## Handoff

## Verification

## Review

## Discussion
"""


def require(condition, message):
    if not condition:
        raise ValueError(message)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def next_id(prefix, keys):
    return f"{prefix}-{1 + max((int(k.split('-')[1]) for k in keys), default=0):03d}"


def section(body, name):
    marker = f"## {name}\n"
    require(body.count(marker) == 1, f"Expected one {name} section")
    return body.split(marker)[1].split("\n## ")[0].strip()


def comments(body):
    """Fold append-only discussion into the current set of open questions."""
    entries, pending, reopened = {}, {}, {}
    parts = re.split(r"^### ", section(body, "Discussion"), flags=re.M)
    require(not parts[0].strip(), "Unexpected text before discussion entries")
    for part in parts[1:]:
        line, _, message = part.partition("\n")
        message = message.strip()
        match = HEADER.fullmatch("### " + line)
        require(match and message.strip(), f"Invalid comment: {line}")
        cid, role, kind, timestamp = match.groups()
        require(cid not in entries and role in ROLES and kind in KINDS, line)
        require(datetime.fromisoformat(timestamp).tzinfo, "Comment needs a time zone")
        reply = re.match(r"Reply-To: (C-\d+)\n", message)
        target = reply[1] if reply else None
        if message.startswith("Reply-To:"):
            require(target in entries, f"Unknown reply target in {cid}")
        if kind == "question":
            pending[cid] = message.strip()
        if kind == "decision":
            require(role == "owner", "Only the owner confirms decisions")
        if kind == "resolution":
            require(target in pending, "Expected an open question")
            decision = re.search(r"^Decision: (C-\d+)$", message, re.M)
            require(decision and entries.get(decision[1], ())[:3] == ("owner", "decision", target),
                    "Expected an owner decision replying to this question")
            require(decision[1] not in reopened.get(target, set()), "Expected a new decision")
            del pending[target]
        if kind == "reopen":
            require(target in entries and entries[target][1] == "question", "Expected a question")
            pending[target] = entries[target][3]
            reopened[target] = set(entries)
        entries[cid] = (role, kind, target, message.strip())
    return entries, pending


def check_graph(tasks):
    visited, visiting = set(), set()

    def visit(key):
        require(key in tasks, f"Unknown dependency {key}")
        require(key not in visiting, f"Dependency cycle at {key}")
        if key not in visited:
            visiting.add(key)
            for dep in tasks[key]["depends_on"]:
                visit(dep)
            visiting.remove(key)
            visited.add(key)

    for key in tasks:
        visit(key)


def read_docs(directory, prefix):
    records, bodies, originals = {}, {}, {}
    for path in directory.glob("*.md"):
        raw = path.read_text(encoding="utf-8")
        parts = raw.split("+++\n", 2)
        require(len(parts) == 3 and not parts[0], f"Invalid frontmatter in {path}")
        meta = tomllib.loads(parts[1])
        key = path.stem
        require(re.fullmatch(prefix + r"-\d{3,}", key) and meta.get("id") == key, path)
        require(isinstance(meta.get("title"), str) and meta["title"].strip(), key)
        for field, value in meta.items():
            if field in ("depends_on", "requirements", "bugs", "tasks"):
                require(isinstance(value, list) and all(isinstance(v, str) for v in value)
                        and len(set(value)) == len(value), f"{key}: invalid {field}")
            else:
                require(type(value) in (str, int), f"{key}: unsupported {field}")
        records[key], bodies[key], originals[path] = meta, parts[2], raw
    return records, bodies, originals


class Board:
    def __init__(self, root):
        docs = root / "docs"
        self.base = docs / "backlog"
        self.tasks, self.body, self.original = read_docs(self.base / "tasks", "RPG")
        self.plans, bodies, originals = read_docs(self.base / "iterations", "ITER")
        self.body.update(bodies)
        self.original.update(originals)
        sources = [docs / "vision.md", *(docs / "requirements").glob("*.md")]
        self.brs = set(re.findall(r"\*\*(BR-\d+)\*\*", "\n".join(p.read_text() for p in sources)))
        self.bugs = set(re.findall(r"\[(BUG-\d+)\]", (docs / "bugs/README.md").read_text()))
        self.validate()

    def prepared(self, key):
        body = self.body[key].lstrip()
        description = body.split("\n## ")[0]
        require(description.startswith("# Description\n") and description.removeprefix("# Description").strip(),
                f"{key}: missing description")
        criteria = section(body, "Acceptance criteria")
        checks = re.findall(r"^- \[([ x])\] +\S", criteria, re.M)
        require(checks and len(checks) == len(re.findall(r"^- ", criteria, re.M)),
                f"{key}: expected acceptance checkboxes")
        return checks

    def validate(self):
        self.active, self.membership, self.pending = None, {}, {}
        for key, plan in self.plans.items():
            status = plan["status"]
            require(status in ("draft", "approved", "active", "paused", "completed"), key)
            require(plan["tasks"] and self.body[key].strip(), f"{key}: empty plan")
            if status != "draft":
                require(plan.get("approval", "").strip(), f"{key}: missing owner approval")
            if status == "active":
                require(not self.active, "Multiple active iterations")
                self.active = key
            for task in plan["tasks"]:
                require(task in self.tasks and task not in self.membership, f"Invalid membership {task}")
                self.membership[task] = key
                if status == "completed":
                    require(self.tasks[task]["status"] in ("done", "cancelled"), "Unfinished iteration")
        live = []
        for key, task in self.tasks.items():
            status = task["status"]
            require(status in STATES and task["type"] in TYPES, key)
            require(type(task["priority"]) is int and 1 <= task["priority"] <= 4
                    and task["estimate"] in ("S", "M", "L"), f"{key}: priority or estimate")
            for field in ("depends_on", "requirements", "bugs"):
                task.setdefault(field, [])
            require(set(task["requirements"]) <= self.brs, f"{key}: unknown BR")
            require(set(task["bugs"]) <= self.bugs, f"{key}: unknown BUG")
            body = self.body[key].lstrip()
            try:
                self.pending[key] = comments(body)[1]
            except ValueError as error:
                raise ValueError(f"{key}: {error}") from error
            for name in ("Technical notes", "Handoff", "Verification", "Review"):
                section(body, name)
            if status in LIVE | {"ready", "done"}:
                plan = self.plans.get(self.membership.get(key), {})
                require(plan.get("approval") and plan["status"] != "draft", f"{key}: unapproved")
                checks = self.prepared(key)
                require(task["type"] != "bug" or task["bugs"], f"{key}: missing BUG")
            if status in LIVE:
                live.append(key)
                require(plan["status"] in ("active", "paused"), f"{key}: inactive iteration")
                require(all(self.tasks[d]["status"] == "done" for d in task["depends_on"]),
                        f"{key}: unfinished dependency")
            if status == "blocked":
                require(task.get("resume_status") in LIVE | {"draft", "ready"}
                        and task.get("reason", "").strip() and section(body, "Handoff"),
                        f"{key}: missing block context")
            if status == "done":
                require(" " not in checks and not self.pending[key] and section(body, "Verification")
                        and section(body, "Review").startswith("Passed:"), f"{key}: incomplete evidence")
        require(len(live) <= 1, "Another task is already running")
        self.live = live
        check_graph(self.tasks)

    def eligible(self):
        if not self.active or self.live:
            return []
        keys = self.plans[self.active]["tasks"]
        return sorted((k for k in keys if self.tasks[k]["status"] == "ready"
                       and not self.pending[k]
                       and all(self.tasks[d]["status"] == "done" for d in self.tasks[k]["depends_on"])),
                      key=lambda k: self.tasks[k]["priority"])

    def save(self, key):
        self.validate()
        group, records = ("tasks", self.tasks) if key in self.tasks else ("iterations", self.plans)
        path = self.base / group / f"{key}.md"
        record = records[key]
        record["updated_at"] = now()
        header = "\n".join(f"{k} = {json.dumps(v, ensure_ascii=False)}" for k, v in record.items())
        require(tomllib.loads(header) == record, "Metadata cannot round-trip")
        raw = f"+++\n{header}\n+++\n{self.body[key]}"
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf-8") as f:
            temp = Path(f.name)
            f.write(raw)
        try:
            require(all(p.read_text(encoding="utf-8") == old for p, old in self.original.items()),
                    "Backlog changed during operation, reload")
            require(path in self.original or not path.exists(), "ID already exists")
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)
        return key

    def iteration(self, args):
        action, key = args.action, args.id
        if action == "create":
            key = next_id("ITER", self.plans)
            require(args.title and args.goal and args.tasks, "Supply --title, --goal and --tasks")
            require(len(set(args.tasks)) == len(args.tasks), "Duplicate task")
            self.plans[key] = dict(id=key, title=args.title, status="draft", tasks=args.tasks)
            self.body[key] = f"\n# Goal\n\n{args.goal}\n"
        else:
            plan = self.plans[key]
            allowed, dest = {
                "approve": ({"draft"}, "approved"),
                "start": ({"approved", "paused"}, "active"),
                "pause": ({"active"}, "paused"),
                "complete": ({"active"}, "completed"),
                "reopen": ({"completed"}, "paused"),
            }[action]
            require(plan["status"] in allowed, f"Cannot {action} {key}")
            if action == "approve":
                require(args.owner, "Supply --owner with the explicit approval")
                for task in plan["tasks"]:
                    self.prepared(task)
                    require(not self.pending[task], f"{task}: open questions")
                plan["approval"] = args.owner
                plan["approved_at"] = now()
            if action == "reopen" or (action == "complete" and any(
                    self.tasks[k]["status"] == "cancelled" for k in plan["tasks"])):
                require(args.owner, "Supply --owner with the revised owner decision")
                self.body[key] += f"\n{now()} | owner | {action} | {args.owner}\n"
            plan["status"] = dest
        return self.save(key)

    def update(self, args):
        cmd = args.cmd
        if cmd == "iteration":
            return self.iteration(args)
        if cmd == "create":
            key = next_id("RPG", self.tasks)
            self.tasks[key] = dict(id=key, title=args.title, type=args.type, status="draft",
                                   priority=args.priority, estimate=args.estimate, created_at=now(),
                                   depends_on=args.depends_on, requirements=args.requirements, bugs=args.bugs)
            checks = "\n".join(f"- [ ] {c}" for c in args.check)
            self.body[key] = "\n" + BODY.format(description=args.description, criteria=checks)
            return self.save(key)

        key = args.id
        task, body = self.tasks[key], self.body[key]
        old = task["status"]
        if cmd == "priority":
            task["priority"] = args.value
            return self.save(key)
        if cmd in ("comment", "resolve"):
            entries, _ = comments(body)
            cid = next_id("C", entries)
            if cmd == "resolve":
                role, kind = "orchestrator", "resolution"
                message = f"Reply-To: {args.question}\nDecision: {args.decision}\n"
            else:
                role, kind = args.author, args.kind
                message = f"Reply-To: {args.reply}\n" if args.reply else ""
                require(args.text.strip() and not re.search(r"^#{1,3} ", args.text, re.M),
                        "Supply comment text without headings")
                message += args.text
            self.body[key] = body.rstrip() + f"\n\n### {cid} | {role} | {kind} | {now()}\n\n{message}\n"
            return self.save(key) + "#" + cid

        if cmd == "block":
            require(old in LIVE | {"draft", "ready"}, "Cannot block task")
            task.update(status="blocked", reason=args.reason, resume_status=old)
        elif cmd == "resume":
            require(old == "blocked" and not self.pending[key], "Resolve all questions before resuming")
            task["status"] = task.pop("resume_status")
            del task["reason"]
        elif cmd in ("cancel", "reopen"):
            require(args.owner.strip(), "Supply the owner decision")
            require((old in ("cancelled", "done")) == (cmd == "reopen"), f"Cannot {cmd} {key}")
            task["status"] = "draft" if cmd == "reopen" else "cancelled"
            task.pop("reason", None)
            task.pop("resume_status", None)
            cid = next_id("C", comments(body)[0])
            self.body[key] = body.rstrip() + f"\n\n### {cid} | owner | decision | {now()}\n\n{cmd}: {args.owner}\n"
            if cmd == "reopen":
                task.pop("corrections", None)
                criteria = section(body, "Acceptance criteria")
                if criteria:
                    self.body[key] = self.body[key].replace(criteria, criteria.replace("- [x] ", "- [ ] "), 1)
        else:
            source, dest = {
                "prepare": ("draft", "ready"), "start": ("ready", "in_progress"),
                "review": ("in_progress", "review"), "request-changes": ("review", "in_progress"),
                "complete": ("review", "done"),
            }[cmd]
            require(old == source and not self.pending[key], f"{key}: expected {source} without questions")
            if cmd == "start":
                require(key in self.eligible(), "Task is unavailable")
            if cmd == "review":
                require(section(body, "Verification"), "Record verification first")
            if cmd == "request-changes":
                task["corrections"] = task.get("corrections", 0) + 1
                require(task["corrections"] <= 2, "Correction limit reached. Block and report.")
            task["status"] = dest
        if cmd in ("request-changes", "reopen"):
            for name in ("Verification", "Review"):
                evidence = section(self.body[key], name)
                if evidence:
                    before, after = self.body[key].split(f"## {name}\n", 1)
                    self.body[key] = before + f"## {name}\n" + after.replace(evidence, "", 1)
                    cid = next_id("C", comments(self.body[key])[0])
                    self.body[key] += f"\n### {cid} | orchestrator | progress | {now()}\n\nPrevious {name}\n{evidence}\n"
        if task["status"] in LIVE | {"done"}:
            require(self.active and self.membership.get(key) == self.active, "Iteration is inactive")
        return self.save(key)

    def query(self, args):
        cmd = args.cmd
        if cmd == "show":
            record = self.tasks[args.id] if args.id in self.tasks else self.plans[args.id]
            return {"metadata": record, "body": self.body[args.id]}
        if cmd == "validate":
            return {"valid": True, "tasks": len(self.tasks), "iterations": len(self.plans)}
        if cmd == "questions":
            return {f"{k}#{cid}": text for k, questions in self.pending.items()
                    if self.tasks[k]["status"] != "cancelled" for cid, text in questions.items()}
        if cmd == "decisions":
            return {f"{k}#{cid}": item[3] for k in self.tasks
                    for cid, item in comments(self.body[k])[0].items() if item[1] == "decision"}
        eligible = self.eligible()
        if cmd == "summary":
            return {"iterations": {k: v["status"] for k, v in self.plans.items()},
                    "active": self.active, "running": self.live, "eligible": eligible,
                    "blocked": {k: t["reason"] for k, t in self.tasks.items() if t["status"] == "blocked"},
                    "questions": sum(len(q) for k, q in self.pending.items()
                                     if self.tasks[k]["status"] != "cancelled")}
        keys = {"ready": eligible, "next": eligible[:1],
                "blocked": [k for k, t in self.tasks.items() if t["status"] == "blocked"]}.get(cmd, sorted(self.tasks))
        return [dict(self.tasks[k], iteration=self.membership.get(k)) for k in keys]


READ = "summary list show validate ready next blocked questions decisions".split()


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="cmd", required=True)
    for name in READ + "prepare start review request-changes block resume cancel reopen complete comment resolve priority".split():
        sub = commands.add_parser(name)
        if name not in READ or name == "show":
            sub.add_argument("id")
        if name == "block":
            sub.add_argument("--reason", required=True)
        if name == "priority":
            sub.add_argument("value", type=int, choices=range(1, 5))
        if name in ("cancel", "reopen"):
            sub.add_argument("--owner", required=True)
        if name == "comment":
            sub.add_argument("--author", choices=ROLES, required=True)
            sub.add_argument("--kind", choices=KINDS, required=True)
            sub.add_argument("--reply")
            sub.add_argument("--text", required=True)
        if name == "resolve":
            sub.add_argument("question")
            sub.add_argument("--decision", required=True)
    sub = commands.add_parser("create")
    sub.add_argument("--title", required=True)
    sub.add_argument("--type", choices=TYPES, required=True)
    sub.add_argument("--priority", type=int, default=3)
    sub.add_argument("--estimate", choices=["S", "M", "L"], required=True)
    sub.add_argument("--description", required=True)
    sub.add_argument("--check", action="append", required=True)
    for flag in ("--depends-on", "--requirements", "--bugs"):
        sub.add_argument(flag, nargs="+", default=[])
    sub = commands.add_parser("iteration")
    sub.add_argument("action", choices="create approve start pause complete reopen".split())
    sub.add_argument("id", nargs="?")
    sub.add_argument("--title")
    sub.add_argument("--goal")
    sub.add_argument("--tasks", nargs="+")
    sub.add_argument("--owner")
    return cli


def run(args, root=ROOT):
    # Serialize CLI operations without leaving a lock file in the repository.
    fd = os.open(root / "docs/backlog", os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_SH if args.cmd in READ else fcntl.LOCK_EX)
        board = Board(root)
        return board.query(args) if args.cmd in READ else board.update(args)
    finally:
        os.close(fd)


if __name__ == "__main__":
    cli = parser()
    try:
        result = run(cli.parse_args())
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except (ValueError, KeyError, OSError, TypeError, AttributeError) as error:
        cli.error(str(error))
