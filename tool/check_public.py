"""Public-repo guard: refuses a commit that would publish internal business material.

Lesson files carry the tag weybig:lesson-topics; only they may use business-analysis words (go-to-market,
revenue, business model...), because there those words are lesson topics, not our business.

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
# Words that mark OUR internal planning: blocked in every file, lesson or not.
BLOCKED_TEXT = [
    r"\bfounder\b", r"\bruling\b", r"\bruled\b", r"business plan", r"\binvestors?\b", r"\bvaluation\b",
    r"draft for the founder", r"\binternal only\b",
    r"\b\d{12}\b(?=.*(aws|account))",  # an AWS account number
]
# Business-analysis words. Our own go-to-market, revenue or business model must never go public, but the lessons
# TEACH these topics. So they are allowed only in a file tagged as lesson content with LESSON_TAG (founder 14-Dec:
# "tag them as lesson topics... so we should not get mixed up"). Tag a new lesson file the same way.
LESSON_TAG = "weybig:lesson-topics"
BUSINESS_TEXT = [
    r"go-to-market", r"\bgtm strategy\b", r"\brevenue\b", r"business model", r"\bmonetis", r"\bmonetiz",
    r"\bunit economics\b", r"\bcustomer acquisition\b", r"\bsign-?up funnel\b", r"\bgrowth plan\b",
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
            words = BLOCKED_TEXT if LESSON_TAG in body else BLOCKED_TEXT + BUSINESS_TEXT
            for p in words:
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
