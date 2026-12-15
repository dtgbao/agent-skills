# Agent Skills

Small collection of reusable skills, plugins, and local agent presets for Codex, Cursor, Claude
Code, Devin, and GitHub Copilot.

This repo is a source tree for reusable instruction bundles. Standalone skills live under `skills/`, while installable plugins live under `plugins/` and can bundle multiple related skills.

## Standalone skills

| Skill                     | Purpose                                                                                              |
| ------------------------- | ---------------------------------------------------------------------------------------------------- |
| `design-pattern`          | Provide TypeScript implementations and tradeoffs for the 22 Gang of Four design patterns.            |
| `code-architect`          | Design decisive feature architectures and implementation blueprints from existing codebase patterns. |
| `code-explore`            | Trace feature execution paths, architecture layers, dependencies, and implementation details.        |
| `frontend-ui-engineering` | Build accessible, responsive, production-quality interfaces and components.                          |
| `react-best-practices`    | Provide focused React and TypeScript architecture, state, composition, and testing guidance.         |
| `refine-prompt`           | Refine a draft prompt with the eight components and a base framework.                                |

## Plugins

| Plugin                                             | Purpose                                                                                                                    | Bundled skills                                                    |
| -------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------- |
| [`fullstack-dev`](plugins/fullstack-dev/README.md) | Coordinate full-stack work from focused context and requirements through implementation, review, operations, and launch.   | `index` router plus focused engineering workflows                 |
| [`llm-wiki`](plugins/llm-wiki/README.md)           | Turn sources into a persistent, interlinked Markdown wiki in a Git repository.                                             | `llm-wiki`                                                        |
| [`sdd`](plugins/sdd/README.md)                     | Interview the user to a shared intent. Write gated specs (requirements or bugfix, design, sliced tasks). Run the tasks one at a time, in waves, or all in one runner. Review the code against the spec. | `spec-new`, `spec-analyze`, `spec-sync`, `spec-run`, `spec-review`, `spec-setup` |

## Install plugins with Claude Code

Add the GitHub repository as a marketplace:

```text
/plugin marketplace add dtgbao/agent-skills
```

Then install any bundled plugin:

```text
/plugin install fullstack-dev@bao-plugins
/plugin install llm-wiki@bao-plugins
/plugin install sdd@bao-plugins
```

## Install plugins with GitHub Copilot

Add the GitHub repository as a Copilot plugin marketplace:

```bash
copilot plugin marketplace add dtgbao/agent-skills
```

Then install any bundled plugin:

```bash
copilot plugin install fullstack-dev@bao-plugins
copilot plugin install llm-wiki@bao-plugins
copilot plugin install sdd@bao-plugins
```

## Use plugins with Cursor

Cursor supports the root Agent Plugins manifests in this repository without conversion. To use the
collection as a Cursor team marketplace, open **Dashboard → Plugins**, add a marketplace, choose
**Import from Repo**, and enter `https://github.com/dtgbao/agent-skills`.

To publish a plugin in Cursor's public marketplace, submit this repository for review at
[cursor.com/marketplace/publish](https://cursor.com/marketplace/publish).

## Install plugins with Devin

Devin plugin support is currently a closed beta. After access is enabled, install the repository's
meta-plugin to install all bundled plugins:

```bash
devin plugins install dtgbao/agent-skills
```

For managed distribution, add `"dtgbao/agent-skills"` to `requiredPlugins` under
**Settings → Resources → Plugins**. The root Devin meta-plugin pulls in each plugin from its
repository subdirectory.

## Repository layout

```text
.
├── .claude-plugin/
│   └── marketplace.json # Claude Code marketplace metadata
├── .cursor-plugin/
│   └── marketplace.json # Cursor marketplace metadata
├── .devin-plugin/
│   └── plugin.json      # Devin marketplace meta-plugin
├── .github/
│   └── plugin/
│       └── marketplace.json # GitHub Copilot marketplace metadata
├── .agents/
│   └── plugins/         # Local plugin marketplace metadata
├── plugins/
│   └── <plugin>/
│       ├── plugin.json       # Portable Agent Plugins manifest
│       ├── .claude-plugin/   # Claude Code plugin metadata
│       ├── commands/         # Optional Claude Code command entrypoints
│       └── skills/           # Skills bundled by the plugin
└── skills/
    ├── <skill>/SKILL.md # Main instructions
    ├── <skill>/references/
    ├── <skill>/agents/
    ├── <skill>/assets/
    └── <skill>/evals/
```

## Notes

- Plugin roots follow the [Agent Plugins 1.0.0 specification](https://agent-plugins.org/), with
  client-specific compatibility metadata retained only where needed.
- Reference files stay next to the skill that uses them.
