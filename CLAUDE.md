# viknash.com

Personal resume website for viknash.com (static HTML, no build step).

## Commit after every prompt

- After every prompt that changes any file in this project, write a commit message that describes what changed and why, then commit the change. Do this before replying that the work is done. Don't batch several prompts into one commit.
- Stage files by name (`git add <files>`), not `git add -A`, so nothing unintended is included.
- Commit subject: imperative, 72 characters or fewer; add a body when the reason isn't obvious.
- End every commit message with the attribution line given in the session's system reminder (currently `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`).
- Commit only. Push to GitLab (`origin`) only when the user asks.
- Never amend or force-push without being asked.

## Documentation and changelog after every prompt

- After every prompt that changes the project, update the documentation to match (`README.md`, and this file if the workflow changed) in the same change. Don't leave docs describing old behaviour.
- Maintain `CHANGELOG.md` (Keep a Changelog style: newest first, dated `YYYY-MM-DD`, grouped under Added / Changed / Fixed / Removed). Add an entry for every prompt that changes a file in this project.
- Commit the code, documentation and changelog updates together in one commit per prompt, with a message that describes what changed and why.

## Credentials never go into git

- Secrets (API keys, tokens, passwords, private keys, cookies, session or browser profiles, `.env`) live only in `.env` or the environment. `.env` is git-ignored; keep `.env.example` with variable names and empty values.
- Never hard-code a secret in source, tests, docs, config, logs or commit messages, and never paste one into a file. Read it from the environment (e.g. `os.environ["API_KEY"]`).
- Before each commit run `git diff --cached` and check that no secret is in it. The `.githooks/pre-commit` hook also blocks the obvious cases. Never bypass it with `--no-verify`.
- If a secret has been committed: stop, don't push, tell the user so it can be revoked, and remove it from history only if the user asks.

## Background services (managed by the workspace dashboard)

- Anything that runs in the background or on a schedule is a systemd **user** unit, never cron, nohup, tmux or screen.
- Unit files live in `systemd/` in this repo, named `<project>-<thing>.service|timer|path`, each with a `Description=`, `WorkingDirectory=%h/projects/<project>` and `ExecStart=%h/projects/<project>/.venv/bin/python -u <script>.py`. Output goes to stdout/stderr (the journal), and units hold no secrets (the app reads `.env`). Daemons: `Type=simple`, `Restart=on-failure`, `WantedBy=default.target`. Scheduled jobs: a `Type=oneshot` service plus a `.timer` (`Persistent=true`, `WantedBy=timers.target`). File triggers: a `.path` plus a oneshot service.
- List every unit in `services.json` at the project root (format in the workspace `CLAUDE.md`). Keep it in step whenever a unit is added, renamed or removed, and check it with `/home/ubuntu/projects/dashboard.py --check`.
- `./setup.sh` links `systemd/*` into `~/.config/systemd/user`. Start and enable with the dashboard or `systemctl --user enable --now <unit>`.
- Document the services in the README (what each does and when it runs).
