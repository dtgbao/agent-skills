# Quick Plan

One pass. Questions first, zero gates between artifacts.

## Steps

1. Questions. Run steps 1–2 of `<root>/shared/discovery.md`. Then ask ≤4 questions per call, ≤2 calls. Gaps: success, not doing, constraint, edge cases, stack. Each question: your guess first, with its reason. Skip what prompt answers.
   - Done when: every ambiguity that changes design is answered or assumed (assumption listed in brief Assumptions).
2. Draft in order, no stop: `brief.md` → `requirements.md` → `design.md` → `tasks.md`. Formats in `<root>/shared/artifacts/`; properties per `<root>/shared/correctness.md`. Set every phase `draft`.
   - Done when: four files exist, each artifact's Done-when list holds.
3. One question: Approve all | Analyze requirements | Refine. Approve all → every phase `approved`. Then tell user: `/spec-run <name>`.

Domain unfamiliar or high-risk → recommend Requirements-First instead.
