# Requirements-First

Order: brief → requirements → design → tasks. Gate after each (`<root>/shared/gate.md`).

## Steps

1. Discover per `<root>/shared/discovery.md`.
   - Done when: `brief` phase `approved`.
2. Draft `requirements.md` from brief per `<root>/shared/artifacts/requirements.md`. Set phase `draft`.
   - Done when: artifact's Done-when list holds.
3. Gate. Offer `/spec-analyze` first when: >8 requirements, money/health/compliance domain, or ambiguity seen.
4. Draft `design.md` per `<root>/shared/artifacts/design.md`. Properties per `<root>/shared/correctness.md`.
   - Done when: artifact's Done-when list holds.
5. Gate.
6. Draft `tasks.md` per `<root>/shared/artifacts/tasks.md`.
   - Done when: artifact's Done-when list holds.
7. Gate. Then tell user: `/spec-run <name>`.

Spec phases write specs only. Code waits for `/spec-run`.
