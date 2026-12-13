#!/usr/bin/env bash
# history.sh <repo>: rebuild the lending fixture in <repo> as dated commits.
# The commit messages hold the reasons that spec-scout must find.
set -euo pipefail
cd "$1"
git init -q
export GIT_AUTHOR_NAME="Linh Pham" GIT_AUTHOR_EMAIL="linh@kiosk.dev" GIT_COMMITTER_NAME="Linh Pham" GIT_COMMITTER_EMAIL="linh@kiosk.dev"
c() { GIT_AUTHOR_DATE="$1" GIT_COMMITTER_DATE="$1" git commit -q -m "$2" -m "$3"; }
T=$(mktemp -d)
cp src/lending/loans.py src/lending/__init__.py tests/test_loans.py "$T/"

stage() {
python3 - "$1" <<'PY'
import sys
step = int(sys.argv[1])
loans = open("src/lending/loans.py").read()
init = open("src/lending/__init__.py").read()
tests = open("tests/test_loans.py").read()
def sub(s, a, b):
    assert a in s, a
    return s.replace(a, b)
final_fee = '''    days_late = (returned - due).days
    if days_late < 0:
        return Decimal("0.00")
    return (DAILY_FEE * max(days_late, 1)).quantize(Decimal("0.01"))'''
decimal_fee = '''    days_late = (returned - due).days
    if days_late <= 0:
        return Decimal("0.00")
    return (DAILY_FEE * days_late).quantize(Decimal("0.01"))'''
float_fee = '''    days_late = (returned - due).days
    if days_late <= 0:
        return 0.0
    return round(DAILY_FEE * days_late, 2)'''
limit = '''        if len(self.active_loans(member_id)) >= MAX_LOANS:
            raise LoanError(f"loan limit reached: {member_id}")
'''
if step < 7:
    loans = sub(loans, final_fee, decimal_fee)
if step < 4:
    loans = sub(loans, "MAX_LOANS = 3\n", "")
    loans = sub(loans, limit, "")
    init = sub(init, "MAX_LOANS, ", "").replace('"MAX_LOANS", ', "")
    i = tests.index("def test_loan_limit")
    j = tests.index("def test_early_return_is_free")
    tests = tests[:i] + tests[j:]
if step < 3:
    loans = sub(loans, decimal_fee, float_fee)
    loans = sub(loans, "from decimal import Decimal\n", "")
    loans = sub(loans, 'DAILY_FEE = Decimal("0.25")', "DAILY_FEE = 0.25")
    loans = sub(loans, 'fee: Decimal = Decimal("0.00")', "fee: float = 0.0")
    loans = sub(loans, "-> Decimal:", "-> float:")
    tests = sub(tests, "from decimal import Decimal\n", "")
    tests = tests.replace('Decimal("0.00")', "0.0").replace('Decimal("0.75")', "0.75")
open("src/lending/loans.py", "w").write(loans)
open("src/lending/__init__.py", "w").write(init)
open("tests/test_loans.py", "w").write(tests)
PY
}

echo 'from .catalog import Book, Catalog' > src/lending/__init__.py
git add README.md pyproject.toml src/lending/__init__.py src/lending/catalog.py tests/test_catalog.py
c "2026-02-02T09:00:00" "Scaffold lending package" "Stdlib only at runtime. The branch kiosks run a locked Python with no pip (OPS-7). pytest and hypothesis are dev-only."

cp "$T/loans.py" "$T/__init__.py" src/lending/; cp "$T/test_loans.py" tests/; stage 2
git add src/lending tests/test_loans.py
c "2026-02-09T09:00:00" "Add Library loans (#4)" "The Library never reads the clock. Callers pass today, so tests stay deterministic and branches in other time zones agree on due dates."

cp "$T/loans.py" "$T/__init__.py" src/lending/; cp "$T/test_loans.py" tests/; stage 3
git add src/lending tests/test_loans.py
c "2026-02-23T09:00:00" "Use Decimal for late fees (#7)" "Fees are Decimal, never float. Float fees drifted by one cent in the monthly member statement."

cp "$T/loans.py" "$T/__init__.py" src/lending/; cp "$T/test_loans.py" tests/; stage 4
git add src/lending tests/test_loans.py
c "2026-03-09T09:00:00" "Limit members to 3 active loans (#9)" "Branch policy LIB-12: a member holds at most 3 books at one time. Desk staff cannot override the limit."

cat > src/lending/holds.py <<'PY'
from collections import deque

_QUEUE: dict[str, deque[str]] = {}


def place_hold(library, member_id: str, isbn: str) -> None:
    if not library.is_on_loan(isbn):
        raise ValueError(f"book is not on loan: {isbn}")
    _QUEUE.setdefault(isbn, deque()).append(member_id)


def next_member(isbn: str) -> str | None:
    q = _QUEUE.get(isbn)
    return q.popleft() if q else None
PY
git add src/lending/holds.py
c "2026-03-23T09:00:00" "Add holds queue (#11)" "Members queue for a book that is on loan. The first member in the queue gets the book next."

git rm -q src/lending/holds.py
c "2026-03-30T09:00:00" "Revert \"Add holds queue (#11)\" (#14)" "The queue lived in a module-level dict, so queue state leaked between Library instances. Each branch has its own Library, and a member at one branch got a hold at another branch. Do not bring holds back until each Library owns its queue."

cp "$T/loans.py" "$T/__init__.py" src/lending/; cp "$T/test_loans.py" tests/
git add src/lending tests/test_loans.py
c "2026-04-13T09:00:00" "Charge a minimum of one day for late books (#16)" "Desk staff asked for a minimum charge of one day on late books."

rm -rf "$T"
git add -A
git diff --cached --quiet || c "2026-04-13T10:00:00" "Sync fixture files" "Eval fixture sync."
