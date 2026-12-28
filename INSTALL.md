# Installation guide for AI agents

You are here because a user asked you to install this skill. Follow the steps in order.

The skill is the folder `skills/seo-optimizer`, not the whole repository. Installation copies the
files and then verifies the local runtime. It needs no administrator rights.

## 1. Choose the scope

Install for the user (all projects), unless they asked for the current project only.

## 2. Install

**With Node.js 22.20 or later.** Replace `AGENT` with your own id: `claude-code`, `codex`, `cursor`,
`gemini-cli`, `github-copilot`, `opencode`, `windsurf`, or another from the
[full list](https://github.com/vercel-labs/skills/blob/main/docs/agents.md).

```bash
npx -y skills add Dididond/seo-optimizer --skill seo-optimizer --agent AGENT --global --yes
```

For the current project only, leave out `--global`.

**Without Node.js.** Clone the repository to a temporary folder:

```bash
git clone --depth 1 https://github.com/Dididond/seo-optimizer
```

Copy `skills/seo-optimizer` from it into the skills folder of your agent, then delete the clone:

| Agent | All projects | One project |
| --- | --- | --- |
| Claude Code | `~/.claude/skills/` | `.claude/skills/` |
| Codex, Cursor, Gemini CLI, GitHub Copilot, OpenCode, Windsurf | `~/.agents/skills/` | `.agents/skills/` |

If `seo-optimizer` already exists there, ask the user before you replace it.

## 3. Check

1. `seo-optimizer/SKILL.md` exists in the skills folder.
2. Python 3.10 or later is available (`python --version` or `python3 --version`). Without it the
   guidance works, but the audit scripts do not. Tell the user, and do not install Python unasked.
3. From the installed `seo-optimizer` folder, run the environment check. Use `python3` where
   `python` is missing.

   ```bash
   python scripts/verify_setup.py
   ```

   The check validates the Python version and the required bundled components.

## 4. Tell the user

- Where the skill was installed
- That a new session may be needed before the agent sees it
- An example to try: "Check the SEO of this project and fix what you can"

## Update or remove

```bash
npx -y skills update seo-optimizer --global
npx -y skills remove seo-optimizer --global
```

For a copy made by hand, replace or delete the `seo-optimizer` folder.
