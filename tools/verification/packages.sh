#!/bin/sh
set -eu
image=$(uv run --no-sync -m tools.verification.images)
echo "Verification image $image"
trial() {
    host=$1
    variant=$2
    set --
    if [ "$variant" = installed ]; then
        set -- .claude-plugin .codex-plugin .agents/plugins skills README.md
    fi
    COPYFILE_DISABLE=1 tar --format=ustar --exclude='__pycache__' --exclude='*.pyc' --exclude='.gitkeep' -cf - \
        "$@" -C "$PWD/tools/verification" package-trial.sh -C "$PWD/tests/fixtures" service |
    docker run --rm -i --pull=never --network=none --read-only --cap-drop=ALL --security-opt=no-new-privileges \
        --tmpfs /tmp:rw,nosuid,nodev --tmpfs /home/agent:uid=10001,gid=10001,mode=0700 \
        -e DISABLE_TELEMETRY=1 -e npm_config_offline=true "$image" bash -ec '
        source /opt/checks/.venv/bin/activate
        mkdir /tmp/src
        tar -xf - -C /tmp/src
        mv /tmp/src/package-trial.sh /tmp/trial.sh
        mv /tmp/src/service /tmp/proj
        cd /tmp/proj
        sha256sum server.js request.txt > /tmp/inputs
        sh /tmp/trial.sh "$1" "$2" >&2
        sha256sum --check --status /tmp/inputs
        cat /tmp/inputs
    ' sh "$host" "$variant"
}

for cli in claude codex; do
    baseline=$(trial "$cli" baseline)
    installed=$(trial "$cli" installed)
    test -n "$baseline" && test "$baseline" = "$installed" || exit 1
    printf '%s matched inputs\n%s\n' "$cli" "$baseline"
done
trial standalone installed
