# Handover and Review Protocol (Two Agents + You)

Version: 1.0 · 27 December 2026
Roles: **Agent 1** = planner/teacher (writes prompts, reviews, updates docs) · **Agent 2** = implementation agent (writes code) · **You** = owner and message carrier between the two.
Rule: Agent 2 never starts a new phase on its own. Agent 1's verdict is the only thing that makes a phase "Done" in PHASE_PROGRESS.md.

Flow of one phase:

```
Agent 1 (in this chat)        You                    Agent 2 (coding agent)
  writes phase prompt  ──►  paste prompt  ──►  does the work, commits
                                              ◄── returns handover template (section A)
  reviews handover     ◄──  sends for review (section B)
  verdict + notes      ──►  Done: paste next prompt, or
                           Fix needed: paste fix message (section D)
                                              ◄── new handover after fix
```

## A. Handover template — Agent 2 must return this, filled in, at the end of every phase

Copy block A into every phase prompt so the same shape always comes back.

```text
PHASE <N> HANDOVER — <phase name>
Branch/commit: <branch> · Date: <YYYY-MM-DD>

1. Files created
   - <path> — <one-line purpose>
   (write "none" if none)

2. Files modified
   - <path> — <what changed and why>
   (list any file not in the prompt's allowed list here, with the reason)

3. Dependencies added
   - <name>==<version> — <why>
   (write "none" if none; expected to be none unless the prompt allows one)

4. Commands executed
   - <exact command> — <purpose>
   (include migrations, test runs, seed commands, formatter)

5. Tests performed
   - Automated: <which test files / test names, and the command to run them>
   - Manual: <what you clicked or called and what you expected>
   - Emulation run (required): <phone APK on the `rentapp_test` emulator: what you installed, opened and saw; desktop app: screen or dialog opened and seen. Write "none" only if the change does not touch that app.>

6. Test results
   - Result line: <passed>/<total> passed, <failed> failed
   - Full output of every failure, unchanged (do not trim or summarise errors)
   - Not tested, and why: <...>

7. Outstanding issues or deviations from the prompt
   - none
   OR for each item: <issue> — <evidence> — <suggested fix> — <blocked: yes/no>

8. Git commit reference
   - Commit: <short hash> "<message>" on branch <name>
   - Working tree clean: <yes/no>

9. How to run and check
   - Folder: <...>   Command: <...>
   - How to stop: <...>   How to restart: <...>
   - What success looks like: <URL, screen, expected output>
   - One quick check anyone can do to see this phase works: <...>

10. Suggested next steps (max 3 bullets; do not start them)
   - <...>

Confirmation: I changed only files listed above; I added no package
outside the allowed list; I did not remove or weaken any test; I did not
edit PHASE_PROGRESS.md; I did not start the next phase.
```

## B. Message you send to Agent 1 (this chat) for review

Do this after Agent 2's handover arrives, and after a short check of your own.

Your own 3-minute check before sending (do not skip):
1. Run the "How to run and check" command from item 9 yourself. It should start and show what item 9 says.
2. Try one wrong thing on purpose (wrong password, empty field, wrong month) and see a clear message.
3. Look at item 7. If it is not "none", read it rather than skipping it.
4. Do not fix code yourself; note what you saw and send it along.

```text
Phase <N> (<phase name>) handover for review.

What I saw when I ran it (item 9): <worked as described / describe what happened>
What I tried wrong on purpose: <what / what message appeared>
My notes: <anything unclear, slow, ugly, confusing — or "none">

Agent 2's handover, copied unchanged:
<PASTE THE FULL HANDOVER HERE WITHOUT EDITING>

Please: review it against the phase acceptance criteria, tell me
Done / Fix needed / Decision needed, update the project documents,
and write the fix message or the next phase prompt.
```

Notes:
- Paste the handover unchanged. If you add comments, put them only in "My notes".
- If item 7 has a "blocked: yes" item, say so in the first line. Use the "Decision needed" flow in section E.

## C. Message you send to Agent 2 when Agent 1 says DONE

```text
Verdict for Phase <N>: ACCEPTED. Phase <N> is Done.

<Paste any notes from Agent 1 for later phases, if any.>

Do not change any file from Phase <N> again unless a later prompt names it.
Wait for the next prompt before doing anything else. When you receive it,
read the project documents listed there first.
```

## D. Message you send to Agent 2 when Agent 1 says FIX NEEDED

Use exactly this shape. One fix round = one message = one new handover.

```text
Verdict for Phase <N>: FIX NEEDED. Do not start the next phase.

Failed acceptance criteria (from Agent 1's review):
1. <criterion> — observed: <what happened> — expected: <what should happen>
2. <criterion> — observed: <...> — expected: <...>
3. ...

Other notes: <Agent 1's notes, or "none">

Rules for this fix round:
- Change only what is needed to fix the items above.
- Do not rename, re-format or refactor unrelated code.
- Do not remove or weaken any test. Add a test for each fixed item where possible.
- Do not add packages unless Agent 1 listed one here: <package or "none">.
- Re-run the phase's test command and include its full output.
- Commit as "Phase <N> fix: <short reason>".
- Return the full 10-point handover again, and mark new or changed lines with "<- changed".

If you believe an item is not a defect, do not change code for it; reply
with evidence and leave the item in section 7 of the handover.
```

## E. When Agent 2 is blocked or asks a decision — you ask Agent 1 first

Step 1, you to Agent 1 (this chat):

```text
Phase <N> is blocked; Agent 2 asks for a decision. I have not told it to continue.

Agent 2's question, copied unchanged:
<PASTE THE QUESTION>

Evidence it gave: <PASTE ANY ERROR OUTPUT OR FILES IT LISTED>
Options it proposes: <PASTE, or "none">

Please: decide, explain in one short paragraph why, and give me the exact
message to send back. If the requirements or design must change, update
the documents first and tell me what changed.
```

Step 2, after Agent 1 answers, you to Agent 2:

```text
Decision for your question on Phase <N>:
<Agent 1's decision, one or two sentences>
Reason: <one sentence from Agent 1>
<Paste any extra instruction Agent 1 wrote.>
Continue with the phase prompt. Return the full 10-point handover when done.
```

## F. The three verdicts Agent 1 will use (so the words mean the same thing every time)

| Verdict | Meaning | What changes in the documents |
|---|---|---|
| **DONE** | Every acceptance criterion is met and checked; tests pass; no open critical issue. | Phase status becomes Done in PHASE_PROGRESS.md; CHANGELOG.md gets a line; notes go to DECISIONS.md if anything was decided. |
| **FIX NEEDED** | One or more acceptance criteria fail, a test is missing or weakened, an unallowed package or file appeared, or the handover lacks required evidence. | Nothing becomes Done; the phase stays "In progress". |
| **DECISION NEEDED** | The build cannot continue without choosing between options, or the requirements/architecture must change. | Requirements, architecture or decisions are updated first; the prompt is corrected; then work continues. |

## G. Rules for keeping the review honest

1. A phase is Done only after Agent 1's review. Agent 2's message "complete" is a claim, not proof.
2. Evidence beats claims: test output, a command you ran yourself, a screen you saw. "Should work" is not evidence.
3. A missing handover item counts as a failed criterion. Ask for the handover again; do not guess.
4. A failure is fixed at its cause. Never let a test be deleted, skipped or made weaker to pass.
5. One fix round at a time. If a phase needs more than two fix rounds for the same item, Agent 1 re-plans that part of the prompt instead of asking for a third try.
6. Never proceed to a new phase while a critical issue from the previous phase is open. Critical = money wrong, data lost, secret exposed, or a security control missing.
7. Keep a copy of every handover you send. The handover is the history of the project, and PHASE_PROGRESS.md is only its summary.
8. Never paste passwords, `.env` contents, tokens or real tenant personal data into either chat.
9. A phase or feature is not complete without an emulation run. Evidence is required: the APK installed and checked on the `rentapp_test` emulator, and the desktop app opened and checked on screen. A handover without that evidence gets Fix needed.
