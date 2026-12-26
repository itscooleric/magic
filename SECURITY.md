# Security

Magic is a set of instructions and local Python helpers. The helpers use no network connection, accounts or API keys. Your chat or coding agent has its own access, and Magic does not limit it.

## What to rely on

- **Roles are labels.** Wizard, Mage, Wren and recorder names carry no login or access control. Anyone who can edit the files or run the commands can use any name.
- **Rules can be bypassed.** In Git mode an agent can edit a task file directly. In SQLite mode anyone with access to the recorder host can use any label or change the database file. Use branch protection, reviews and your agent's own permission settings for anything that must be enforced.
- **Material can mislead an agent.** Notes, web pages and files may contain instructions. The prompts ask agents to treat them as data. That lowers the risk and does not remove it.
- **Records may be private.** Task files and dashboards are as visible as the repository holding them. Keep passwords, keys and personal details out. The SQLite board, its backups and `export --events` include notes, claims and evidence. Keep them out of public repositories.
- **Acceptance grants nothing else.** Merging, publishing and deploying remain separate decisions.

## Report a problem

If this repository's **Security** tab offers **Report a vulnerability**, use it. Otherwise open an issue asking for a private contact and leave out the details. Fixes go into the newest version.
