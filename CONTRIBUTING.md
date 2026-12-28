# Contributing

Corrections are the most useful contribution, because search rules change often.

## Rules

- **Guidance needs a source.** Link to official documentation, or to a test that others can
  repeat. "Everyone recommends it" is not a source.
- **Checks need to be right.** A false positive costs more trust than a missed problem. Add a
  test with the HTML that triggers a check, and one that must not.
- **Scripts use only the Python standard library**, so that they run anywhere without
  installation.
- **Keep it short.** The agent reads this text on every use. Details belong in `references/`,
  not in `SKILL.md`.

## Setup

```bash
git clone https://github.com/Dididond/seo-optimizer
cd seo-optimizer
python -m unittest discover -s tests
```

To add a check, add an entry to `CHECKS` in `skills/seo-optimizer/scripts/audit.py`, call
`self.add(...)` where the problem is detected, and write a test.

## Testing the skill itself

`skills/seo-optimizer/evals/` holds realistic tasks with grading rules. With Claude Code you
can run them with and without the skill. This uses your model quota:

```bash
cd skills/seo-optimizer
claude plugin eval . --scaffold --allow-tools Write,Edit,Bash
```

## Releasing

Update the version in `SKILL.md` and `.claude-plugin/plugin.json`, add a changelog entry, and
tag the commit. A test checks that the versions match.
