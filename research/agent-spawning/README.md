# Agent spawning

A person can start a worker from a command line, inspect each call it makes, or give a model the same controls and take them back between commands. This Stack research workspace contains a runnable terminal panel and the extracted historical A0 spawning sources. Stack owns the experiment. A0 owns its application and PTCNA owns numerical state operations.

## Try it in Termux

From the Stack checkout, with Python 3.10 or later:

```sh
python research/agent-spawning/terminal.py
```

The buttons sit above the prompt. Tab to a button and press Enter to use it. Press `?` to expand or collapse its explanation. Terminal mouse support also enables taps. On a narrow screen, or with `--plain`, type the same action names.

1. Type `spawn`. You start a child. Its grandchild queries the catalog fixture, the child passes that result to the model fixture, and the answer returns to your originating call.
2. Type `replies r2` to inspect the grandchild's API reply. Type `inspect c3` to read its arguments, lineage and result. Type `replies` to see every run again.
3. Type `grant`, then `delegate`. The scripted model now starts that same job. Type `revoke`, then `delegate` again to see the refused call. The trial starts with eight action units shared by all runs. Restart the panel for a fresh trial.

The panel opens inside a terminal. Its command line accepts the listed research actions. Catalog and model replies come from deterministic in-process adapters. No API key, SSH session, or paid request is needed.

For a real HTTP result, start the panel with `--live-github` and press **github** or type `github a0`. It queries public GitHub for Stack, A0, or skill-lib and records the response under its own call ID. The operator can compare it with the fixture replies. Starting the panel sends no requests. A model grant covers only the two fixture sources and spawning.

The panel processes one command at a time. The nested-revocation test injects a takeover between dispatches while a worker is running. Pressing **revoke** during a blocking adapter call requires an asynchronous operator input path in the production interface.

## Where it was developed

| Source at the inspected revision | What to take forward |
| --- | --- |
| [Historical A0 worker](upstream/a0/archive/python/services/) and [spawn and merge tools](upstream/a0/archive/python/services/tools/) | Source for queued work, inherited parent/root/depth, depth and fanout caps, atomic PostgreSQL claims, heartbeat, retries, fork/merge and completion logs. The archived worker implements its single-provider mode. |
| [Historical A0 Claude SDK adapter and role definitions](upstream/a0/archive/a0/adapters/) | A separate parent delegates to named roles, including Phi, Psi, Omega, Jury and Bandit. This path depends on the SDK. |
| [Current A0 Forge](https://github.com/The-Interdependency/a0/blob/39ca3daef999129668bbb1918eda0280e8a6a557/apps/server/src/index.js#L729-L845) and [tool loop](https://github.com/The-Interdependency/a0/blob/39ca3daef999129668bbb1918eda0280e8a6a557/apps/server/src/index.js#L1298-L1472) | The create route gives an agent its own conversation and participant. The fork route creates a child record and delegates numerical state copying to PTCNA. A separate streamed chat loop handles tools and owner approvals. Starting a child job and delivering its reply across these routes is the missing integration. |
| [skill-lib lifecycle instructions](https://github.com/The-Interdependency/skill-lib/blob/b3bcb5f51c19dd9f5e61a38a4d7cb72af178c9cc/agent-instantiation/SKILL.md) and [Termux launcher](https://github.com/The-Interdependency/skill-lib/blob/b3bcb5f51c19dd9f5e61a38a4d7cb72af178c9cc/tools/ai.sh#L405-L429) | The instructions describe historical A0. The launcher already attaches Termux to persistent VM tmux panes and reads their logs. |
| [a0ucns](https://github.com/The-Interdependency/a0ucns/tree/2e77ed603add0360cf027205853cfa61f573943d/archive), [a0-betatest Agent Lab](https://github.com/The-Interdependency/a0-betatest/blob/d30b25c9dcfdcce87dfbe3de9bf72fb3ac309a5d/archive/backend/api_agent_lab.py#L159-L195), [Odysseus](https://github.com/The-Interdependency/odysseus-a0/blob/076bb5ee2a6808849202d899e8849f65c42ef05a/src/ai_interaction.py#L571-L625) | Respectively a historical mirror, per-user instances with volatile sub-memory, and session-to-model messaging. These answer different parts of the design. |

[The extraction receipt](SOURCE_RECEIPT.json) binds every included A0 file to its upstream path, Git blob, SHA-256, full revision and archive tree. The twelve Python files are verbatim source for inspection. Their [original license](upstream/a0/archive/LICENSE) travels with them. Other owner-side dependencies include [the run and log schema](https://github.com/The-Interdependency/a0/blob/39ca3daef999129668bbb1918eda0280e8a6a557/archive/shared/schema.ts#L691-L729) and the [state adapter](https://github.com/The-Interdependency/a0/blob/39ca3daef999129668bbb1918eda0280e8a6a557/archive/python/engine/ptcna_state.py#L314-L339). The panel exercises the independently written trial. Source checks exercise selected extracted functions in isolation.

## From panel to operating interface

| Part | Interface required |
| --- | --- |
| Command line and controls | Keep the prompt in reach while opening button help. Drive buttons, typed commands and authorized model actions from one backend action catalog. Include arguments, destination, effect, scope, and display help in each action description. |
| Interactive shell | Label the session **Phone** or **VM**. Run a PTY on the chosen host. Forward input, output, resize and interrupt, and reattach to the same session. Reuse the VM tmux session behind `ai.sh`. A phone-local shell needs its own Termux-side process. |
| Replies | Give shell, ordinary API, MCP, model, and child-run results a common event envelope. Keep request ID, source, actor, run/parent/root, pending/completed/failed status, payload type and full result or artifact handle. Concurrent calls can finish out of order. The UI should filter by source or run and show sibling replies together. A0 already has [comparison layouts and MCP cards](https://github.com/The-Interdependency/a0/blob/39ca3daef999129668bbb1918eda0280e8a6a557/apps/web/gui-msdmd.mjs#L87-L139). |
| Model control | A human can spawn a worker directly or grant the model a set of actions for a run. Children can receive a narrower scope. Check ownership, grant and remaining budget at dispatch. Reclaim blocks future dispatch throughout the grant's descendants. Report what in-flight work actually stopped and what already completed. |
| Durable recursion | Persist child, parent, root, owner, budget reservation and idempotency key together before acknowledging a spawn. Claim once per attempt, attribute each reply, deliver completion to the waiting parent, handle restart and duplicate delivery. Rate/usage exhaustion must leave a resumable job or a visible terminal outcome. |
| Optional system overlay | A native floating panel over other Android apps uses the draw-over-other-apps grant. Android draws the panel, while a separately authorized channel carries shell I/O. Termux `RUN_COMMAND` supports discrete jobs and result callbacks. An interactive PTY needs a session transport. [Android overlay](https://developer.android.com/reference/android/view/WindowManager.LayoutParams#TYPE_APPLICATION_OVERLAY) · [Termux command intent](https://github.com/termux/termux-app/wiki/RUN_COMMAND-Intent) |

## Reproduce the result

```sh
python -m unittest discover -s research/agent-spawning -p 'test_*.py' -v
python research/agent-spawning/spawn_trial.py
python tools/check_stack_consistency.py
```

| Claim | Falsifier or result |
| --- | --- |
| An API result survives recursive delegation. | The transcript must show the grandchild's catalog value consumed by its parent, with the final reply tied to the initiating call. |
| One dispatcher honors model control. | A revoked descendant or an out-of-scope call reaching its adapter fails the trial. The suite also exercises direct human spawning, shared-budget exhaustion, depth, fanout and adapter failure. |
| The extracted context maintains lineage. | Concurrent sibling tasks must retain their own parent and depth. Returning from the grandchild must restore the outer state. |
| An old A0 success receipt proves queue insertion. | **Falsified.** The archived handler returns `spawned` after an injected insert failure. A successor must acknowledge a committed child or return an error. |
| A run's parent ID identifies the numerical state used to fork. | The archived executor reads the primary engine for each claim, including nested claims. The logical run parent and the engine parent must be tracked separately. |

## hmmm

An independent repository would own run identity, scoped dispatch, delegation, budgets, and reply delivery. A0 would consume that contract for chat and tools. Termux would consume it for operator control. Graduation needs an installable artifact accepted by both surfaces, including a restart between a real child's call and its reply. Live provider grandchildren, PTY reattachment, production cost accounting, and physical handset interaction remain open.
