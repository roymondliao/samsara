#!/bin/sh
set -fu
op=
fail() {
    printf '{"v":1,"op":"%s","status":"%s","reason":"%s"}\n' "$op" "$2" "$3"
    exit "$1"
}

mode=execute
if [ "${1-}" = --formal ]; then
    mode=formal
    shift
elif [ "${1-}" = --probe ]; then
    mode=probe
    shift
fi
if [ "$mode" = formal ]; then
    case "${1-}" in
        tla-check) [ "$#" -ge 4 ] || fail 2 invalid operation ;;
        lean-check) [ "$#" -eq 3 ] || fail 2 invalid operation ;;
        *) fail 2 invalid operation ;;
    esac
    versions=3.14
else
    [ "$#" -eq 1 ] || fail 2 invalid operation
    case "$1" in
        compare-observations|check-evidence) versions="3.14 3.13 3.12" ;;
        dispatch-preflight|dispatch-record-reply|judge-validate|evaluation-prepare|evaluation-match) versions=3.14 ;;
        *) fail 2 invalid operation ;;
    esac
fi
op=$1

case "$0" in
    /*/scripts/run.sh) scripts=${0%/*} ;;
    *) fail 3 blocked installation ;;
esac
runner=$scripts/runtime.py
[ ! -L "$0" ] && [ ! -L "$scripts" ] && [ ! -L "$runner" ] &&
    [ -f "$runner" ] && [ -r "$runner" ] && [ -f "$scripts/../SKILL.md" ] ||
    fail 3 blocked installation

host_path=:${PATH-}:
PATH=/usr/bin:/bin
export PATH
unset CDPATH VIRTUAL_ENV CONDA_PREFIX __PYVENV_LAUNCHER__
cd -P "$scripts" 2>/dev/null || fail 3 blocked installation

try_python() {
    [ -x "$1" ] && [ ! -d "$1" ] && [ ! -f "${1%/*}/../pyvenv.cfg" ] || return 0
    actual=$("$1" -I -S -B -c 'import sys
if sys.implementation.name == "cpython" and sys.prefix == sys.base_prefix:
    print("%d.%d" % sys.version_info[:2])' </dev/null 2>/dev/null) || return 0
    case " $versions " in
        *" $actual "*)
            interpreter=$1
            shift
            exec "$interpreter" -I -S -B "$runner" "$mode" "$@" ;;
    esac
}

# Use only standard installation directories explicitly present on the host PATH.
for dir in /opt/homebrew/bin /usr/local/bin /usr/bin /bin; do
    case "$host_path" in *:"$dir":*) ;; *) continue ;; esac
    for version in $versions; do try_python "$dir/python$version" "$@"; done
    case "$dir" in
        /usr/bin|/bin) [ ! -d /System/Library ] || continue ;;
    esac
    try_python "$dir/python3" "$@"
done

case "${HOME-}" in /*) ;; *) fail 127 blocked runtime_missing ;; esac
for dir in /opt/homebrew/bin /usr/local/bin /usr/bin "$HOME/.local/bin"; do
    case "$host_path" in *:"$dir":*) ;; *) continue ;; esac
    [ -x "$dir/uv" ] || continue
    for version in $versions; do
        python=$(/usr/bin/env -i HOME="$HOME" PATH="$PATH" "$dir/uv" python find \
            --system --managed-python --no-project --no-config --no-cache \
            --no-python-downloads --offline "$version" </dev/null 2>/dev/null) || continue
        case "$python" in /*) try_python "$python" "$@" ;; esac
    done
    break
done
fail 127 blocked runtime_missing
