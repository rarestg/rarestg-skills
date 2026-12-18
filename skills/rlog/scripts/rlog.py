"""rlog init [--workspace SLUG] [--team KEY] [--seed]
rlog labels [GROUP | --brief]
rlog query [--search TEXT] [--label NAME]... [--state STATE]... [--limit N] [--json]
rlog AREA WORK 'Title' BODY [LABEL...] [--done RESULT | --park] [--dry-run]
rlog note [KEY-N] BODY [--dry-run]
rlog body KEY-N [BODY] [--dry-run] [--if-match SHA256]
rlog update KEY-N [--add-label LABEL]... [--state STATE] [--dry-run]
rlog done [KEY-N] 'Result' [RESULT]
rlog park [KEY-N] ['Next step']
rlog resume KEY-N
rlog on [HH:MM] | off | status

Use - for Markdown on stdin. --dry-run previews writes without saving.
rlog body KEY-N reads the exact Markdown. Pass BODY to replace it.
--if-match checks the previous body's SHA-256. Use explicit IDs in agents.
Labels use exact names or GROUP:ID across numbered groups. See rlog labels.
Use - for an absent role on teams without that label group.
--seed creates generic starter labels on a fresh team. It is optional.
Linear may format HTTPS links and relate issues. No mentions, embeds or PR associations.
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID

import timer

if os.name == "nt":
    import msvcrt
else:
    import fcntl

ROOT = Path(__file__).resolve().parent
DEFAULTS = json.loads((ROOT / "defaults.json").read_text())
CONFIG = Path(os.getenv("XDG_CONFIG_HOME") or Path.home() / ".config") / "rlog/config.json"
REFERENCE = re.compile(r"\b[A-Za-z][A-Za-z0-9_]*-[0-9]+\b")
URL = re.compile(r"(?i)\b[a-z][a-z0-9+.-]*://[^\s]*")
LOOKUP = """query($key:String!){
  viewer{id} organization{urlKey}
  teams(first:2,filter:{key:{eq:$key}}){nodes{
    id key visibility viewerMembership{id} members(first:2){nodes{id}}
    states(first:250){nodes{id name type position}}
  }}
}"""


def linear(workspace, args, query=None):
    env = dict(os.environ, LINEAR_IGNORE_ENV_FILE="1")
    env.pop("LINEAR_API_KEY", None)
    try:
        result = subprocess.run(
            ["linear", "--workspace", workspace, "--no-input", *args],
            cwd=ROOT,
            input=query,
            encoding="utf-8",
            capture_output=True,
            env=env,
        )
    except FileNotFoundError:
        raise SystemExit("Install the linear CLI on PATH, then run linear auth login.")
    if result.returncode:
        hint = (
            "Run linear auth login."
            if result.returncode == 4
            else "Check the workspace and linear auth list."
        )
        raise SystemExit((result.stderr or result.stdout or "Linear failed.").strip() + "\n" + hint)
    return result.stdout


def api(query, **variables):
    raw = linear(config["workspace"], ["api", "--variables-json", json.dumps(variables)], query)
    response = json.loads(raw)
    if response.get("errors") or not response.get("data"):
        raise SystemExit(f"Linear failed. Check before retrying. {response.get('errors')}")
    return response["data"]


def inspect_team():
    key = config["team_key"]
    data = api(LOOKUP, key=key)
    teams = data["teams"]["nodes"]
    if data["organization"]["urlKey"] != config["workspace"]:
        raise SystemExit("Workspace mismatch. Use the workspace URL slug with rlog init.")
    if len(teams) != 1 or teams[0]["key"] != key:
        raise SystemExit(
            f"Team {key} not found in this workspace. Check linear auth list and rlog init."
        )
    team = teams[0]
    if not team["viewerMembership"]:
        raise SystemExit(f"Join {key} before using rlog with it.")
    if team["visibility"] != "private":
        print(
            f"Warning: {key} is {team['visibility']}, not private. Check who can see your work.",
            file=sys.stderr,
        )
    return team, dict(
        team_id=team["id"],
        viewer_id=data["viewer"]["id"],
        visibility=team["visibility"],
        solo=len(team["members"]["nodes"]) == 1,
    )


def init(args):
    parser = argparse.ArgumentParser(prog="rlog init", allow_abbrev=False)
    parser.add_argument("--workspace")
    parser.add_argument("--team")
    parser.add_argument("--seed", action="store_true")
    opts = parser.parse_args(args)
    try:
        workspace = (opts.workspace or input("Linear workspace slug: ")).strip()
        key = (opts.team or input("Team key: ")).strip().upper()
    except EOFError:
        raise SystemExit("Run rlog init --workspace SLUG --team KEY.")
    if not workspace or not re.fullmatch(r"[A-Z][A-Z0-9_]*", key):
        raise SystemExit("Supply a workspace slug and a valid team key.")
    config.update(workspace=workspace, team_key=key)
    team, pins = inspect_team()
    roles = DEFAULTS["roles"]
    if CONFIG.is_file():
        try:
            old = load_config()
        except SystemExit:
            old = None
        if old and old["team_id"] == pins["team_id"]:
            roles = old["roles"]
    config.update(pins, roles=roles)
    print(f"{workspace} / {key} · {team['visibility']} · {team['id']}")
    if opts.seed:
        seed()
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=CONFIG.parent, mode="w", delete=False) as f:
        json.dump(config, f, indent=2)
        f.write("\n")
    os.replace(f.name, CONFIG)
    print("Configured", CONFIG)


def load_config():
    try:
        cfg = json.loads(CONFIG.read_text())
        for key in ("workspace", "team_key", "team_id", "viewer_id", "visibility"):
            if not isinstance(cfg[key], str) or not cfg[key]:
                raise ValueError
        UUID(cfg["team_id"])
        if not isinstance(cfg["solo"], bool) or not all(
            isinstance(cfg["roles"][role], str) for role in DEFAULTS["roles"]
        ):
            raise ValueError
        return cfg
    except (OSError, KeyError, ValueError, TypeError):
        raise SystemExit(f"rlog is not configured or {CONFIG} is invalid. Run rlog init.")


def state_for(states, kind):
    candidates = [s for s in states if s["type"] == kind]
    if not candidates:
        raise SystemExit(f"Team has no {kind} workflow state.")
    return min(candidates, key=lambda s: (s["name"] != DEFAULTS["states"][kind], s["position"]))


def query(args):
    parser = argparse.ArgumentParser(prog="rlog query", allow_abbrev=False)
    parser.add_argument("--search")
    parser.add_argument("--label", action="append")
    parser.add_argument("--state", action="append")
    parser.add_argument("--limit")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--no-pager", action="store_true")
    parser.parse_args(args)
    args = [a for a in args if a != "--no-pager"]
    print(
        linear(
            config["workspace"],
            ["issue", "query", "--team", config["team_id"], "--no-pager", *args],
        ),
        end="",
    )


def text(value, *, title=False):
    if not value.strip():
        raise SystemExit("Empty text is not allowed.")
    if re.search(r"(?<!@)@(?!@)|<\s*/?\s*user\b", value, re.I):
        raise SystemExit("Remove mentions and user tags.")
    if title and (
        REFERENCE.search(value)
        or URL.search(value)
        or "\n" in value
        or re.search(r"#\d+|[\r<>]", value)
    ):
        raise SystemExit("Use a plain one-line title. Put links and PR numbers in References.")
    if re.search(r"!\[|<\s*(?:img|attachment|mention)\b", value, re.I):
        raise SystemExit("Use outbound links instead of embedded attachments or mentions.")
    for match in URL.finditer(value):
        try:
            parsed = urlsplit(match.group())
            if parsed.scheme != "https" or not parsed.hostname:
                raise ValueError
        except ValueError:
            raise SystemExit("Use HTTPS for outbound URLs.")
        if parsed.hostname.lower().rstrip(".").split(".")[-2:] == ["linear", "app"]:
            if re.search(r"/(?:profiles?|users?)/", parsed.path, re.I):
                raise SystemExit("Remove links that mention a Linear user.")
    return value


def markdown(argument):
    return text(sys.stdin.buffer.read().decode("utf-8") if argument == "-" else argument)


def show_body(value):
    sys.stdout.buffer.write(value.encode("utf-8"))


def read_issue(key):
    if not re.fullmatch(re.escape(config["team_key"]) + r"-[1-9][0-9]*", key):
        raise SystemExit(f"Specify a ticket on the configured team, e.g. {config['team_key']}-1.")
    issue = api(
        """query($id:String!){issue(id:$id){
      id identifier url description team{id} state{type}}}""",
        id=key,
    )["issue"]
    if not issue or issue["team"]["id"] != config["team_id"] or issue["identifier"] != key:
        raise SystemExit("Refusing to use an issue outside the configured team.")
    return issue


def body_command(args):
    parser = argparse.ArgumentParser(prog="rlog body")
    parser.add_argument("key", type=str.upper)
    parser.add_argument("body", nargs="?")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--if-match", metavar="SHA256")
    options = parser.parse_args(args)
    issue = read_issue(options.key)
    current = issue["description"] or ""
    if options.body is None:
        show_body(current)
        return
    if (
        options.if_match is not None
        and hashlib.sha256(current.encode()).hexdigest() != options.if_match
    ):
        raise SystemExit("Description changed. Re-read it and merge edits before retrying.")
    proposed = markdown(options.body)
    if options.dry_run:
        show_body(proposed)
        return
    if current != proposed:
        latest = read_issue(options.key)
        if latest["id"] != issue["id"] or latest["description"] != issue["description"]:
            raise SystemExit("Description changed. Re-read it and merge edits before retrying.")
        result = api(
            """mutation($id:String!,$i:IssueUpdateInput!){
          issueUpdate(id:$id,input:$i){success issue{description}}}""",
            id=issue["id"],
            i={"description": proposed},
        )["issueUpdate"]
        if not result["success"]:
            raise SystemExit("Description update failed. Check the issue before retrying.")
        check_stored(options.key, proposed, result["issue"]["description"])
    print(options.key, issue["url"])


def check_stored(key, proposed, stored):
    if stored != proposed:
        print(
            f"{key} saved. Linear normalized Markdown. Read back before editing.", file=sys.stderr
        )


def get_labels():
    page, result = None, []
    while True:
        q = """query($filter:IssueLabelFilter!,$cursor:String){
          issueLabels(first:250,after:$cursor,filter:$filter){
            nodes{id name isGroup groupType parent{name groupType}} pageInfo{hasNextPage endCursor}}}"""
        data = api(q, filter={"team": {"id": {"eq": config["team_id"]}}}, cursor=page)[
            "issueLabels"
        ]
        result.extend(data["nodes"])
        if not data["pageInfo"]["hasNextPage"]:
            return result
        page = data["pageInfo"]["endCursor"]


def seed():
    plan = []
    for mode in ("singleSelect", "multiSelect"):
        for group, values in DEFAULTS[mode].items():
            plan.append(dict(name=group, isGroup=True, groupType=mode))
            plan.extend(dict(name=name, isGroup=False, parent=group) for name in values)
    existing = get_labels()
    # Resume a partial seed, but never mix the starter set into an unrelated taxonomy.
    for item in existing:
        shape = dict(name=item["name"], isGroup=item["isGroup"])
        if item["isGroup"]:
            shape["groupType"] = item["groupType"]
        else:
            shape["parent"] = (item["parent"] or {}).get("name")
        if shape not in plan:
            raise SystemExit("Seed requires a fresh team. No labels written.")
    ids = {item["name"]: item["id"] for item in existing}
    for row in plan:
        if row["name"] in ids:
            continue
        if not row["isGroup"]:
            row["parentId"] = ids[row.pop("parent")]
        created = api(
            """mutation($i:IssueLabelCreateInput!){
            issueLabelCreate(input:$i){success issueLabel{id team{id}}}}""",
            i=dict(teamId=config["team_id"], **row),
        )["issueLabelCreate"]
        if not created["success"] or created["issueLabel"]["team"]["id"] != config["team_id"]:
            raise SystemExit("Label creation failed. Check rlog labels before retrying.")
        ids[row["name"]] = created["issueLabel"]["id"]
    print(f"Seeded {len(ids) - len(existing)} groups and labels.")


def group_name(label):
    return (label["parent"] or {}).get("name", "Other")


def family(group):
    return re.sub(r" (?:[2-9]|[1-9][0-9]+)$", "", group)


def in_group(label, name):
    group = group_name(label)
    return name.casefold() in (group.casefold(), family(group).casefold())


def list_labels(args):
    if len(args) > 1:
        raise SystemExit("Usage: rlog labels [GROUP | --brief]")
    groups = {}
    for label in get_labels():
        if label["isGroup"]:
            continue
        group = group_name(label)
        if args and args != ["--brief"]:
            if not in_group(label, args[0]):
                continue
            if group.casefold() != args[0].casefold():
                group = family(group)
        else:
            group = family(group)
        groups.setdefault(group, []).append(label["name"])
    for group, values in sorted(groups.items()):
        if args != ["--brief"] or len(values) <= 50:
            print(group, "·", " | ".join(sorted(values)))


def resolve(names, roles=()):
    labels = get_labels()
    values = [x for x in labels if not x["isGroup"]]
    selected, singles = [], set()
    for i, name in enumerate(names):
        required = config["roles"][roles[i]] if i < len(roles) else None
        if required and name == "-" and not any(in_group(x, required) for x in values):
            continue
        found = [x for x in values if x["name"] == name]
        group, sep, suffix = name.partition(":")
        if sep and group and suffix and not found:
            found = [
                x
                for x in values
                if in_group(x, group) and (x["name"] == suffix or x["name"].endswith(" " + suffix))
            ]
        if required and len(found) > 1:
            found = [x for x in found if in_group(x, required)]
        if len(found) != 1:
            raise SystemExit(
                f"Unknown or ambiguous label {name!r}. See rlog labels (case-sensitive)."
            )
        item = found[0]
        if required and not in_group(item, required):
            raise SystemExit(f"Expected {required} label, got {name!r}.")
        if item["id"] in selected:
            continue
        if item["parent"] and item["parent"]["groupType"] != "multiSelect":
            single = family(group_name(item))
            if single in singles:
                raise SystemExit(f"Pick only one {single} label.")
            singles.add(single)
        selected.append(item["id"])
    return selected


def create(args, states):
    parser = argparse.ArgumentParser(prog="rlog", allow_abbrev=False)
    parser.add_argument("area")
    parser.add_argument("work")
    parser.add_argument("title")
    parser.add_argument("body")
    parser.add_argument("extra", nargs="*")
    flags = parser.add_mutually_exclusive_group()
    flags.add_argument("--done", metavar="RESULT")
    flags.add_argument("--park", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    options = parser.parse_intermixed_args(args)
    body = markdown(options.body)
    names = [options.area, options.work]
    roles = ["area", "work"]
    kind = "unstarted" if options.park else "started"
    if options.done is not None:
        kind = "completed"
        names.append(options.done)
        roles.append("result")
    state = state_for(states, kind)
    names.extend(options.extra)
    item = dict(
        teamId=config["team_id"],
        stateId=state["id"],
        title=text(options.title, title=True),
        description=body,
        useDefaultTemplate=False,
        labelIds=resolve(names, roles),
    )
    if options.dry_run:
        print(item["title"], "·", state["name"], "·", " | ".join(names), file=sys.stderr)
        show_body(body)
        return
    created = api(
        """mutation($i:IssueCreateInput!){issueCreate(input:$i){
      success issue{identifier url description team{id} state{id}}}}""",
        i=item,
    )["issueCreate"]
    if (
        not created["success"]
        or created["issue"]["team"]["id"] != config["team_id"]
        or created["issue"]["state"]["id"] != state["id"]
    ):
        raise SystemExit("Unexpected creation response. Check the team before retrying.")
    check_stored(created["issue"]["identifier"], body, created["issue"]["description"])
    if kind == "started":
        ACTIVE.write_text(created["issue"]["identifier"])
    print(created["issue"]["identifier"], created["issue"]["url"])


def update(issue, change):
    changed = api(
        """mutation($id:String!,$i:IssueUpdateInput!){
       issueUpdate(id:$id,input:$i){success issue{team{id} state{id name type}}}}""",
        id=issue["id"],
        i=change,
    )["issueUpdate"]
    if not changed["success"] or changed["issue"]["team"]["id"] != config["team_id"]:
        raise SystemExit("Update failed. Check Linear before retrying.")
    state = changed["issue"]["state"]
    if "stateId" in change:
        if state["id"] != change["stateId"]:
            raise SystemExit("Check the issue state in Linear.")
        if (
            state["type"] != "started"
            and ACTIVE.exists()
            and ACTIVE.read_text().strip() == issue["identifier"]
        ):
            ACTIVE.unlink()
    print(issue["identifier"], state["name"])


def edit(args, states):
    parser = argparse.ArgumentParser(prog="rlog update", allow_abbrev=False)
    parser.add_argument("key", type=str.upper)
    parser.add_argument("--add-label", action="append")
    parser.add_argument("--state")
    parser.add_argument("--dry-run", action="store_true")
    opts = parser.parse_args(args)
    issue = read_issue(opts.key)
    change = {}
    if opts.add_label:
        change["addedLabelIds"] = resolve(opts.add_label)
    if opts.state:
        state = next((s for s in states if s["name"] == opts.state), None)
        if not state and opts.state in DEFAULTS["states"]:
            state = state_for(states, opts.state)
        if not state:
            raise SystemExit(
                "Unknown state. Use a team state name or started, unstarted, completed."
            )
        change["stateId"] = state["id"]
    if not change:
        parser.error("Specify --add-label or --state.")
    if opts.dry_run:
        print(opts.key, opts.add_label or [], opts.state or "")
        return
    update(issue, change)


def action(command, rest, states):
    parser = argparse.ArgumentParser(prog=f"rlog {command}", allow_abbrev=False)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("args", nargs="*")
    opts = parser.parse_intermixed_args(rest)
    if opts.dry_run and command != "note":
        raise SystemExit("Use rlog update KEY-N --state STATE --dry-run to preview state changes.")
    rest = opts.args
    if rest and (
        REFERENCE.fullmatch(rest[0]) or rest[0].upper().startswith(config["team_key"] + "-")
    ):
        key = rest.pop(0).upper()
    else:
        key = "" if command == "resume" or not ACTIVE.exists() else ACTIVE.read_text().strip()
    if len(rest) not in {"note": [1], "done": [1, 2], "park": [0, 1], "resume": [0]}[command]:
        raise SystemExit(__doc__)
    issue = read_issue(key)
    if issue["state"]["type"] not in ("started", "unstarted", "backlog", "triage"):
        raise SystemExit("This issue is closed.")
    if opts.dry_run:
        show_body(markdown(rest[0]))
        return
    change = {}
    if command != "note":
        kind = {"done": "completed", "park": "unstarted", "resume": "started"}[command]
        change["stateId"] = state_for(states, kind)["id"]
    if len(rest) == 2:
        change["addedLabelIds"] = resolve([rest[1]], ["result"])
    if rest:
        note = dict(issueId=issue["id"], body=markdown(rest[0]), doNotSubscribeToIssue=True)
        saved = api(
            "mutation($i:CommentCreateInput!){commentCreate(input:$i){success comment{body}}}",
            i=note,
        )["commentCreate"]
        if not saved["success"]:
            raise SystemExit("Note failed.")
        check_stored(key, note["body"], saved["comment"]["body"])
        print(key, "note saved")
    if command != "note":
        update(issue, change)
    if command == "resume":
        ACTIVE.write_text(key)


def dispatch(args):
    global ACTIVE, config
    command, rest = args[0], args[1:]
    if command == "init":
        config = {}
        init(rest)
        return
    config = load_config()
    ACTIVE = timer.ROOT / config["team_id"] / "active"
    ACTIVE.parent.mkdir(exist_ok=True)
    if command in ("on", "off", "status"):
        if command != "on" and rest:
            raise SystemExit(__doc__)
        timer.control(args)
        if command == "status":
            print("Current issue:", ACTIVE.read_text().strip() if ACTIVE.exists() else "none")
        return
    team, pins = inspect_team()
    if any(config[key] != value for key, value in pins.items()):
        raise SystemExit(
            "Team, account, visibility or solo membership changed. Verify before running rlog init."
        )
    states = team["states"]["nodes"]
    if command == "body":
        body_command(rest)
    elif command == "query":
        query(rest)
    elif command == "labels":
        list_labels(rest)
    elif command == "update":
        edit(rest, states)
    elif command in ("note", "done", "park", "resume"):
        action(command, rest, states)
    else:
        create(args, states)


def main(args):
    if (
        not args
        or args[0] == "help"
        or (args[0] != "init" and any(arg in ("--help", "-h") for arg in args))
    ):
        print(__doc__)
        return
    os.umask(0o077)
    timer.ROOT.mkdir(parents=True, exist_ok=True)
    with (timer.ROOT / "lock").open("a") as lock:
        if os.name == "nt":
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            fcntl.flock(lock, fcntl.LOCK_EX)
        dispatch(args)


if __name__ == "__main__":
    main(sys.argv[1:])
