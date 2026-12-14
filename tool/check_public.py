"""Public-repo guard: refuses a commit that would publish internal business material.

This repository is PUBLIC. Business plans, the business model, how we get people to sign up, pricing / costs /
budgets, founder rulings, competition and partner planning, investor or funding material stay in docs/internal/
(ignored by git) and are never committed (founder, 14-Dec-2026).

Run by the git hook (.git/hooks/pre-commit) on the files being committed, or by hand:
    python tool/check_public.py            # the staged files
    python tool/check_public.py --all      # every tracked file
Exit 1 with the reason when something must not go public.
"""
import re
import subprocess
import sys

BLOCKED_PATHS = [
    r"(^|/)internal/", r"business[_ ]?plan", r"easya", r"investor", r"pitch", r"pricing", r"funding",
    r"(^|/)docs/PLAN_", r"product_decisions", r"competition_management", r"\.(pdf|docx|xlsx|pptx)$",
]
# Words that mark internal planning. Lessons may talk about prices or costs; these phrases are about US.
BLOCKED_TEXT = [
    r"\bfounder\b", r"\bruling\b", r"\bruled\b", r"business plan", r"business model", r"\binvestors?\b",
    r"\bvaluation\b", r"draft for the founder", r"\binternal only\b",
    r"\b\d{12}\b(?=.*(aws|account))",  # an AWS account number
]
ALLOWED = {"tool/check_public.py", ".gitignore", "AGENTS.md"}  # they name the rule itself


def files(all_files):
    cmd = ["git", "ls-files"] if all_files else ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"]
    return [f for f in subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.splitlines() if f]


def text_of(path, all_files):
    if all_files:
        try:
            return open(path, encoding="utf-8", errors="ignore").read()
        except OSError:
            return ""
    r = subprocess.run(["git", "show", f":{path}"], capture_output=True)
    return r.stdout.decode("utf-8", errors="ignore")


def main():
    all_files = "--all" in sys.argv
    problems = []
    for f in files(all_files):
        if f in ALLOWED:
            continue
        low = f.lower()
        for p in BLOCKED_PATHS:
            if re.search(p, low, re.I):
                problems.append(f"{f}: internal file type/name ({p})")
                break
        else:
            if not low.endswith((".md", ".txt", ".dart", ".py", ".json", ".yaml", ".yml", ".html")):
                continue
            body = text_of(f, all_files)
            for p in BLOCKED_TEXT:
                m = re.search(p, body, re.I)
                if m:
                    line = body.count("\n", 0, m.start()) + 1
                    problems.append(f"{f}:{line}: looks internal ('{m.group(0)}')")
                    break
    if problems:
        print("PUBLIC REPO GUARD: not committed - these look like internal business material:")
        for p in problems:
            print("  " + p)
        print("Move them to docs/internal/ (ignored), or remove the internal wording. See AGENTS.md.")
        return 1
    print(f"public-repo guard: {'all tracked' if all_files else 'staged'} files OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
