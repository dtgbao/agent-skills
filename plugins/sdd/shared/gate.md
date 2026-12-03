# Gate

Gate = hard stop after one artifact. Next artifact stays undrafted until gate passes.

1. Show artifact path + count line: brief (directions compared / Not Doing items), requirements (requirements / criteria), design (components / properties), tasks (slices / leaves).
2. Ask: Approve | Request changes. Requirements phase adds: Analyze first (runs `/spec-analyze` flow).
3. Request changes → ask what, edit artifact, repeat from 1.
4. Reply is no decision ("whatever you think", "sounds good", "sure") → ask again with two concrete options. Silence is no approval.
5. Approve → set phase `approved` in `.spec.json`.

Done when: `.spec.json` phase = `approved`.
