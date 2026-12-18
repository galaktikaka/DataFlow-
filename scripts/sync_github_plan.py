"""Create missing project milestones and issues using the GitHub CLI."""

import argparse
import json
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "docs/planning/github-issues.json"


def gh_json(*args: str) -> Any:
    result = subprocess.run(["gh", "api", *args], capture_output=True, text=True, timeout=30)
    if result.returncode:
        raise SystemExit(result.stderr.strip() or "GitHub API request failed")
    return json.loads(result.stdout)


def pages(endpoint: str) -> list[dict[str, Any]]:
    result = gh_json("--paginate", "--slurp", endpoint)
    return [item for page in result for item in page]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Create missing GitHub items")
    parser.add_argument(
        "--plan", choices=("foundation", "backend", "engineering"), default="foundation"
    )
    args = parser.parse_args()
    plan_file = {
        "foundation": PLAN,
        "backend": PLAN.with_name("github-backend-issues.json"),
        "engineering": PLAN.with_name("github-engineering-issues.json"),
    }[args.plan]
    plan = json.loads(plan_file.read_text(encoding="utf-8"))
    repository = plan["repository"]
    if not args.apply:
        print(f"Repository: {repository}")
        print(f"Milestone: {plan['milestone']}")
        for issue in plan["issues"]:
            print(f"{issue['id']} {issue['title']}")
        return

    remote = subprocess.check_output(
        ["git", "remote", "get-url", "origin"], cwd=ROOT, text=True
    ).strip()
    if remote not in {
        f"https://github.com/{repository}.git",
        f"https://github.com/{repository}",
        f"git@github.com:{repository}.git",
    }:
        raise SystemExit("Origin does not match the planned repository")

    base = f"repos/{repository}"
    milestones = pages(f"{base}/milestones?state=all&per_page=100")
    existing = pages(f"{base}/issues?state=all&per_page=100")
    milestone = next((m for m in milestones if m["title"] == plan["milestone"]), None)
    if milestone is None:
        milestone = gh_json(
            "--method",
            "POST",
            f"{base}/milestones",
            "-f",
            f"title={plan['milestone']}",
            "-f",
            f"description={plan['milestone']} development tasks",
        )
    for issue in plan["issues"]:
        prefix = f"{issue['id']} "
        if any(i["title"].startswith(prefix) for i in existing if "pull_request" not in i):
            print(f"Exists: {issue['id']}")
            continue
        body = (
            f"## Goal\n{issue['goal']}\n\n"
            f"## Scope and acceptance\n{issue['acceptance']}\n\n"
            f"## Verification\n{issue['tests']}\n\n"
            f"## Branch\n`{issue['branch']}`\n"
        )
        gh_json(
            "--method",
            "POST",
            f"{base}/issues",
            "-f",
            f"title={prefix}{issue['title']}",
            "-f",
            f"body={body}",
            "-F",
            f"milestone={milestone['number']}",
        )
        print(f"Created: {issue['id']}")


if __name__ == "__main__":
    main()
