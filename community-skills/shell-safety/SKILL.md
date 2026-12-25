---
name: shell-safety
description: Harden shell scripts against word splitting, injection, and silent failures with strict mode, quoting, explicit cleanup, and safe temp files.
when_to_use: Writing or reviewing a bash or sh script, CI step, Makefile recipe, or any command that expands variables, deletes files, or runs on a developer machine.
tags: [shell, bash, security, automation, ci]
version: "0.1.0"
---

# Shell Safety

Most shell incidents are not exotic exploits; they are an unquoted variable, a missing `set -e`, or an `rm -rf` with an empty path.

## The Rule

Quote every expansion, fail fast on every error, and never let data become code. Any value that came from outside the script (user input, filename, environment, API response) is data: pass it as one quoted argument, never `eval` it, and never let it choose a path you delete.

## Procedure

1. Start every bash script with `#!/usr/bin/env bash`, `set -euo pipefail`, and `IFS=$'\n\t'`. For POSIX `sh`, use `set -eu` and check each pipeline stage manually.
2. Quote every expansion: `"$var"`, `"$@"`, `"${arr[@]}"`. Use `${var:?message}` for required values and `${var:-default}` for optional ones; never leave an expansion bare.
3. Pass arguments separately and end option parsing with `--`: `rm -rf -- "${target:?}"`, `grep -F -- "$needle" file`.
4. Never hand untrusted data to `eval`, `bash -c`, `sh -c`, or backticks, and never pipe it into `xargs` without `-0`. Prefer `find ... -print0 | xargs -0` or a `while IFS= read -r -d ''` loop.
5. Create temp files with `mktemp -d`, clean them with `trap 'rm -rf -- "$workdir"' EXIT`, resolve paths before `cd`, and write `cd -- "$dir" || exit 1`.
6. Check exit codes explicitly where `set -e` does not apply: inside `if` conditions, `&&` or `||` chains, and subshells. Capture stderr so failures are diagnosable.
7. Pass secrets through environment variables or file descriptors, never command-line arguments visible in `ps`; turn off xtrace around credentials with `set +x`.
8. Run `shellcheck -x` on every script in CI and fix warnings instead of silencing them with file-wide `# shellcheck disable` directives.

## Anti-patterns

- `rm -rf $DIR/` where `DIR` can be empty or unset. Write `rm -rf -- "${DIR:?}"`.
- `for f in $(ls)` or `for f in $files`: breaks on spaces, newlines, and glob characters. Use `find ... -print0` or `mapfile -d ''`.
- `eval "$cmd"` or `echo "$user_input" | sh` to "handle dynamic options".
- `cat file | grep x | wc -l` with `set -e` off: masks failures and forks needlessly.
- `curl ... | bash` in a script or Dockerfile. Download, verify the checksum, then run.

## Checklist

- [ ] `set -euo pipefail` is present and no failure is swallowed in `if` or `||` chains.
- [ ] Every expansion is quoted and `--` precedes positional arguments.
- [ ] No `eval`, no unquoted `xargs`, no parsing of `ls` output.
- [ ] Temp directories come from `mktemp` and are removed by an `EXIT` trap.
- [ ] Destructive commands carry `${var:?}` guards.
- [ ] `shellcheck -x` passes cleanly.

## Example

```bash
#!/usr/bin/env bash
set -euo pipefail
IFS=$'\n\t'

target="${1:?usage: cleanup.sh <dir>}"
[[ -d "$target" ]] || { echo "not a directory: $target" >&2; exit 1; }

workdir="$(mktemp -d)"
trap 'rm -rf -- "$workdir"' EXIT

find -- "$target" -type f -name '*.tmp' -print0 |
  while IFS= read -r -d '' file; do
    printf 'removing %s\n' "$file"
    rm -f -- "$file"
  done
```
