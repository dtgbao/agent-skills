#!/usr/bin/env bash
# base.sh <repo>: rebuild the base fixture in <repo> as 3 commits whose messages hold the reasons a scout must find.
set -euo pipefail
cd "$1"; git init -q
export GIT_AUTHOR_NAME="Mai Tran" GIT_AUTHOR_EMAIL="mai@shop.dev" GIT_COMMITTER_NAME="Mai Tran" GIT_COMMITTER_EMAIL="mai@shop.dev"
c() { GIT_AUTHOR_DATE="$1" GIT_COMMITTER_DATE="$1" git commit -q -m "$2" -m "$3"; }
cp src/shop/cart.py /tmp/cart.full.$$
git add README.md pyproject.toml src/shop/__init__.py
c "2026-03-02T10:00:00" "Scaffold shop package" "Stdlib only at runtime: the POS terminals cannot install third-party wheels (OPS-41). pytest and hypothesis stay dev-only."
python3 - <<'PY'
p = "src/shop/cart.py"; s = open(p).read()
open(p, "w").write(s.replace('        if unit_price < 0:\n            raise ValueError("unit_price must be >= 0")\n', ""))
PY
git add src/shop/cart.py tests/test_cart.py
c "2026-03-09T10:00:00" "Add Cart with Decimal money (#12)" "Money is Decimal, never float: float totals drifted by one cent in the nightly invoice export. Cart owns line state and subtotal; Line holds data only."
cp /tmp/cart.full.$$ src/shop/cart.py; rm -f /tmp/cart.full.$$
git add src/shop/cart.py
c "2026-04-14T10:00:00" "Reject negative unit_price (#19)" "A bad price import created negative lines, and checkout paid out refunds. Free items stay 0.00. Discounts must never be modelled as negative line prices; apply them to the total."
git add -A; git diff --cached --quiet || c "2026-04-14T11:00:00" "Sync fixture files" "Eval fixture sync."
