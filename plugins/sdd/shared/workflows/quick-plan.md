# Quick Plan

One pass. Questions first, zero gates between artifacts.

## Steps

1. Questions. Ask, ≤4 per call, ≤2 calls: scope, constraints, edge cases, stack. Skip what prompt answers.
   - Done when: every ambiguity that changes design is answered or assumed (assumption listed in Introduction).
2. Draft in order, no stop: `requirements.md` → `design.md` → `tasks.md`. Formats in `<root>/shared/artifacts/`; properties per `<root>/shared/correctness.md`. Set every phase `draft`.
   - Done when: three files exist, each artifact's Done-when list holds.
3. One question: Approve all | Analyze requirements | Refine. Approve all → every phase `approved`. Then tell user: `/spec-run <name>`.

Domain unfamiliar or high-risk → recommend Requirements-First instead.
