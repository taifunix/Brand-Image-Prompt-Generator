# Security and Git Ignore Policy

The repository may be pushed to GitHub. Keep reusable source code, approved
schemas, test fixtures, documentation, and explicitly approved brand policy
under version control. Do not commit:

- API keys, access tokens, passwords, connection strings, private certificates,
  SSH keys, cookies, or Codex/ChatGPT session files;
- MySQL connection configuration, n8n exports containing credentials, Telegram
  bot tokens, and `.env` files;
- unpublished post text, Decision Cards, local traces, generated images, or
  operator feedback;
- unapproved sponsor assets, private partner files, or raw production database
  exports;
- virtual environments, caches, logs, local editor state, and build products.

All real canonical assets and profile/project rules are local by design and are
ignored by Git. Git tracks only `profiles/_template`, generic validation
contracts, and non-brand-specific fixtures. A future change to track assets
would require an explicit decision about copyright, partner distribution, and
repository visibility.
