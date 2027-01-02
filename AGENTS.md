# Agent Guide

## Commit and PR convention

Follow these rules for every change.

1. **Use a branch.** Never commit or push directly to `master`. Create one branch from `master` for each logical change. Use a prefix such as `fix/`, `docs/`, `ci/`, `chore/`, or `feat/`.
2. **Keep changes separate.** Do not mix unrelated work in one branch or pull request. Stage only the files for that change.
3. **Commit only when the user asks.** Run `git diff` and `git log` first. Use a short imperative subject and one or two sentences in the body that say why. End every commit message with:

   ```text
   🤖 Generated with Freebuff
   Co-Authored-By: Freebuff <noreply@freebuff.com>
   ```

   The repository hook `.githooks/commit-msg` rejects a local commit that lacks this footer. Enable it once per clone with `git config core.hooksPath .githooks`.

4. **Open a pull request.** Push the branch and open or update one pull request against `master`. Include a short summary and the checks that were run. Report the pull request link in the reply.
5. **Check before merging.** Run the checks that cover the change. For app or mobile changes, run the CI job and confirm the required checks pass. Do not merge while a required check fails.
6. **Do not rewrite shared history.** Do not force-push or amend a shared branch unless the user asks.

The `master` branch has a GitHub ruleset that requires a pull request and a passing `pytest` check before merge. It also blocks force pushes and branch deletion.
