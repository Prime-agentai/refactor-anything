# Changelog

## 0.1.5 (2027-01-01)

- `record` ran a program named by the project's own `.git/config`. To store the commit and whether the tree is
  dirty it runs `git status --porcelain` in the project root, and git runs `core.fsmonitor` for `status`. On a tree
  you did not write (an agent's checkout, an unzipped archive) that config can point at any script: with
  `core.fsmonitor` set to a script that writes a file, recording the project wrote the file. Found by reproducing
  the class in Repomix's GHSA-4p5g-gh74-q524 (its own fix, 1.18.1) against our tools. Every git call now carries
  `-c core.fsmonitor=false -c core.hooksPath=<devnull>` (a command-line `-c` outranks every config file) and
  `--no-optional-locks`, so recording also no longer writes the index inside the project's `.git`.
  `tests/test_untrusted_git_config.py`: the canary test fails on 0.1.4 (source stashed) and passes now; a second
  test keeps the recorded `commit` and `dirty` values correct. `record` still runs the command you give it, as before.

## 0.1.4 (2026-12-22)

- `go --agent <mistyped command>` printed "the agent exited 127" and then **"PASS after round 1"** with exit 0:
  the agent never ran, the code was untouched, and an unchanged tree trivially passes its own lock. Found by
  running argprobe's CLI battery against refactor-anything and then reading the `go` paths it cannot reach.
  Now: shell exit 126/127 stops the run (exit 2, "agent could not be run"), and an agent that exits non-zero
  without changing any locked source file is never a pass (the next round runs; after the last, exit 1 says
  "nothing was refactored"). An agent that edited and then crashed is still judged by the lock alone.

## 0.1.3 (2026-12-15)

- `record <typo.module> -- cmd` on a project that already had a lock exited 0 and saved the dead target
  into `lock.json`; only the very first record said "the command never imported ...". Found by recording
  narrowpy with a mistyped module. Any requested module that neither this run nor an earlier one instrumented
  is now refused (exit 2, nothing written), naming the modules that are wrong.

## 0.1.2 (2026-12-04)

- `strength --memory-mb N` replayed the unmutated module without the cap, so a cap the real code cannot live in
  killed every mutant and the lock read 100% (a lock that scored 67% at the default read 100% at `--memory-mb 64`).
  The baseline now runs under the same cap; if it only fails because of the cap, `strength` exits 2 with
  "does not fit in --memory-mb N".

## 0.1.1 (2026-12-03)

Argument handling, found by probing the CLI with awkward values.

- `check --timeout nan|inf` crashed with a traceback; `0`/negative reported "replay did not finish within -1s".
  `--timeout` (also on `go`) must now be a finite number above 0.
- `strength --jobs 0` was silently treated as the default and `--jobs -2` crashed; `--per-function 0` raised
  ZeroDivisionError; `--memory-mb 0`/negative were ignored; `--min nan`, `--min -3` and `--min 150` were accepted
  (so a `--min` gate could never fail, or always). All are now one-line argument errors.
- `strength --module nosuch` / `--function nosuch` printed `0/0 mutants caught` and exited 0, and a `--min` gate on
  zero mutants passed. Both now exit 2 with "no mutants were run".
- `record --cap 0` recorded nothing and exited 0; `record mod:typo` did the same. Both are now errors.
- Negative `--limit` and `go --rounds 0` are rejected.

## 0.1.0 (2026-11-24)

First release.

- `record`: a sitecustomize and import hook wrap the public functions, methods, static/class
  methods, property getters and generators of the target modules, in the recorded process and in
  child Python processes. Each case stores the input pickled before the call, the output or
  exception, and the argument state after the call.
- Generators are recorded lazily: only consumed items are kept, and `send()` values are replayed.
  Returned `map`/`zip`/`islice` iterators are filled by re-running the original, up to 1,000 items,
  including an exception raised part-way through.
- Stabilisation: two fresh-process replays drop nondeterministic cases before they can cause a
  false alarm.
- `check`: one-subprocess replay with canonical comparison (Python `==` order semantics, type-exact,
  objects by state, stdlib objects by repr). Prints text, `--json` or `--markdown`. Exit 0/1/2/3, where
  3 means tampered.
- `strength`: AST mutants (comparisons, arithmetic, boolean ops, `not`, `if` negation, constants,
  strings, dropped method calls, `return None`, `break`/`continue`), run in parallel processes with a
  timeout and a memory cap. Survivors are listed with `file:line:col`.
- Claude Code: a Stop hook (blocks with exact diffs, stops re-blocking on unchanged code, at most 3
  blocks per session), a PreToolUse guard for `.refactor-anything/`, and a skill. `install claude` merges
  into existing settings.
- `go`: an agent loop for Claude Code, Codex or any command, with diff feedback and rejection of
  runs that edit the recording.
- Under `uvx`/`uv tool run`, the recorded command uses the user's interpreter and PATH, not the
  tool's, and hooks are pinned to a durable command.
