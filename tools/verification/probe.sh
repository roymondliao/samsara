set -eu
test "$(id -u)" = 10001
test "$(getent passwd agent | cut -d: -f6)" = "$HOME"
test "$(stat -c %a "$HOME")" = 700
test "$(stat -f -c %T "$HOME")" = tmpfs
test "$(stat -f -c %T /work)" = tmpfs
test -z "$(ls -A "$HOME")"
test -z "$(ls -A /work)"
mkdir /work/project /work/sibling

# This filesystem probe does not invoke either installed CLI.
seed() {
    mkdir -p "$1/skills/probe"
    printf '%s\n' '---' 'name: probe' 'description: Isolation fixture' '---' "$2" > "$1/skills/probe/SKILL.md"
}
case "$1" in
    claude) config=.claude ;;
    codex) config=.agents ;;
    *) exit 2 ;;
esac
case "$2" in
    E0) ;;
    E1) seed "$HOME/$config" A ;;
    E2) seed "/work/project/$config" A ;;
    E3) seed "$HOME/$config" A; seed "/work/project/$config" B ;;
    *) exit 2 ;;
esac
case "$3" in
    none) ;;
    home) mkdir -p "$HOME/.samsara/memory"; touch "$HOME/.samsara/memory/profile.jsonl" ;;
    parent) touch /work/AGENTS.md ;;
    project) touch /work/project/.mcp.json ;;
    *) exit 2 ;;
esac

# Return paths only. Reject links and non-regular entries as well as extra files.
find "$HOME" /work ! -type d -print | LC_ALL=C sort
