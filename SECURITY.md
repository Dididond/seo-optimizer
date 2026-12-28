# Security

Report vulnerabilities privately through **Security > Report a vulnerability** on GitHub, not
in a public issue.

What the scripts do:

- The Python audit scripts only read. They send GET requests and write a file only with
  `--output`.
- `audit.py` stays on the host you give it, plus sitemaps on its subdomains and its www or
  non-www twin. It obeys robots.txt unless you pass `--ignore-robots`.
- `core_web_vitals.py` sends the URL you test to Google. It reads an optional key from
  `PAGESPEED_API_KEY`, and never prints it.
- No user data is collected or sent anywhere else.

Web pages can contain text that tries to give instructions to an AI agent. The skill tells the
agent to treat page content as data, but no instruction can guarantee that. Review changes
before you deploy them.
