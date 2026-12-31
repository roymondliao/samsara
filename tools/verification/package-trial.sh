#!/bin/sh
test "$HOME" = /home/agent && test "$PWD" = /tmp/proj && test -f /.dockerenv || exit 2
set -eu
test "$(id -u)" = 10001
test -z "$(ls -A "$HOME")"
name=samsara@samsara-marketplace
node --check server.js
test -s request.txt
if [ "$2" = baseline ]; then
    test -z "$(ls -A /tmp/src)"
    "$1" plugin list > /tmp/list
    ! grep -F 'samsara' /tmp/list || exit 1
    echo "$1 baseline OK"
    exit 0
fi
echo keep > "$HOME/control"
version=$(node -p 'require("/tmp/src/.claude-plugin/marketplace.json").metadata.version')
update_version=$(node -e '
    const [major, minor, patch] = process.argv[1].split(/[+-]/)[0].split(".")
    console.log([major, minor, Number(patch) + 1].join(".") + "-test")
' "$version")
mark_b() {
    sha256sum --check --status /tmp/inputs
    echo 'Test B' >> /tmp/src/skills/samsara/tools/compare-observations/TOOL.md
    for file in /tmp/src/.claude-plugin/plugin.json /tmp/src/.codex-plugin/plugin.json; do
        node -e '
            const [file, version] = process.argv.slice(1)
            const plugin = require(file)
            plugin.version = version
            require("fs").writeFileSync(file, JSON.stringify(plugin))
        ' "$file" "$update_version"
    done
}
check_runtime() (
    skill=$(cd "$1/samsara" && pwd -P)
    cd /tmp/proj
    checksum() { find "$skill" -type f -exec sha256sum {} + | sort | sha256sum; }
    before=$(checksum)
    probe=$(PATH=/usr/local/bin /bin/sh "$skill/scripts/run.sh" --probe compare-observations)
    printf '%s' "$probe" | node -e '
        const result = JSON.parse(require("fs").readFileSync(0))
        if (!result.probe || !result.runtime.startsWith("3.14.")) process.exit(1)
    '
    for op in compare-observations check-evidence; do
        test -s "$skill/tools/$op/input.schema.json"
        node -e '
            const text = require("fs").readFileSync(process.argv[1], "utf8")
            const [input, expected] = [...text.matchAll(/```json\n([\s\S]*?)\n```/g)].map(m => JSON.parse(m[1]))
            require("fs").writeFileSync("/tmp/expected", JSON.stringify(expected))
            process.stdout.write(JSON.stringify(input))
        ' "$skill/tools/$op/TOOL.md" > /tmp/input
        PATH=/usr/local/bin /bin/sh "$skill/scripts/run.sh" "$op" < /tmp/input > /tmp/output
        node -e '
            const read = name => JSON.parse(require("fs").readFileSync("/tmp/" + name))
            require("node:assert/strict").deepEqual(read("output"), read("expected"))
        '
    done
    test "$before" = "$(checksum)"
    test -z "$(find "$skill" -name __pycache__)"
)
check_install() {
    root=$1
    test "$(find "$root" -name SKILL.md)" = "$root/samsara/SKILL.md"
    test -s "$root/samsara/tools/compare-observations/TOOL.md"
    test -s "$root/samsara/tools/compare-observations/scripts/compare.py"
    test -s "$root/samsara/tools/check-evidence/TOOL.md"
    test -s "$root/samsara/tools/check-evidence/scripts/check.py"
    test -s "$root/samsara/playbooks/verification.md"
    test -s "$root/samsara/references/oracle-testing.md"
    test -s "$root/samsara/references/scenario-expansion.md"
    for guide in principles/domain-modeling principles/module-boundaries \
        principles/foundational-thinking principles/vertical-slicing \
        principles/right-sized-engineering principles/idempotency \
        principles/incremental-delivery playbooks/project-kickoff \
        playbooks/architecture-design playbooks/delivery-planning \
        playbooks/opening-a-pr playbooks/babysit playbooks/shipping \
        references/github references/pull-request-template references/review-triage \
        references/evidence-validity references/independent-verification \
        references/project-structure references/vertical-slice-examples \
        playbooks/knowledge-transfer references/reframe \
        references/in-your-own-words references/visual-explanation references/interactive-html \
        references/dependency-planning references/project-tracking \
        references/getting-started references/improvement-strategies \
        principles/delegation playbooks/delegate playbooks/resume \
        references/collaboration-patterns references/worker \
        principles/security-by-design principles/least-privilege \
        principles/trust-boundaries principles/sensitive-data \
        playbooks/threat-modeling playbooks/security-review \
        references/agent-security references/secure-coding \
        references/dependency-security references/security-verification; do
        test -s "$root/samsara/$guide.md" || { echo "Missing guide: $guide.md" >&2; exit 1; }
    done
    test -s "$root/samsara/scripts/observations.py"
    test -s "$root/samsara/tools/formal-verification/TOOL.md"
    test -s "$root/samsara/tools/formal-verification/scripts/verify.py"
    test -s "$root/samsara/tools/formal-verification/scripts/Audit.lean"
    check_runtime "$root"
}
check_install /tmp/src/skills
cp -R /tmp/src/skills "/tmp/read only"
chmod -R a-w "/tmp/read only"
check_install "/tmp/read only"
missing=0
PATH=/tmp/proj /bin/sh "/tmp/read only/samsara/scripts/run.sh" --probe check-evidence > /tmp/missing || missing=$?
test "$missing" = 127
grep -Fx '{"v":1,"op":"check-evidence","status":"blocked","reason":"runtime_missing"}' /tmp/missing
case "$1" in
claude)
    claude plugin validate /tmp/src/.claude-plugin/marketplace.json
    claude plugin marketplace add /tmp/src
    claude plugin install "$name"
    claude plugin list | grep -F "$name"
    check_install "$HOME/.claude/plugins/cache/samsara-marketplace/samsara/$version/skills"
    mark_b
    claude plugin update "$name"
    claude plugin list | grep -F "Version: $update_version"
    updated="$HOME/.claude/plugins/cache/samsara-marketplace/samsara/$update_version/skills"
    check_install "$updated"
    grep -Fx 'Test B' "$updated/samsara/tools/compare-observations/TOOL.md"
    claude plugin uninstall "$name"
    claude plugin list > /tmp/list
    ! grep -F "$name" /tmp/list || exit 1
    ;;
codex)
    codex plugin marketplace add /tmp/src
    codex plugin add "$name"
    codex plugin list -m samsara-marketplace | grep 'installed, enabled'
    check_install "$HOME/.codex/plugins/cache/samsara-marketplace/samsara/$version/skills"
    mark_b
    codex plugin add "$name"
    codex plugin list -m samsara-marketplace | grep -F "$update_version"
    updated="$HOME/.codex/plugins/cache/samsara-marketplace/samsara/$update_version/skills"
    check_install "$updated"
    grep -Fx 'Test B' "$updated/samsara/tools/compare-observations/TOOL.md"
    codex plugin remove "$name"
    codex plugin list -m samsara-marketplace > /tmp/list
    ! grep 'installed, enabled' /tmp/list || exit 1
    ;;
standalone)
    ln -s /opt/checks/node_modules node_modules
    run() { npx --offline skills "$@" --agent codex -y > /tmp/report; }
    run add /tmp/src --skill samsara --copy
    check_install .agents/skills
    mkdir /tmp/entry
    (cd /tmp/entry && ln -s /opt/checks/node_modules node_modules && run add /tmp/src --skill samsara --copy)
    check_install /tmp/entry/.agents/skills
    mark_b
    run add /tmp/src --skill samsara --copy
    check_install .agents/skills
    grep -Fx 'Test B' .agents/skills/samsara/tools/compare-observations/TOOL.md
    run remove samsara
    test ! -e .agents/skills/samsara
    check_install /tmp/entry/.agents/skills
    ! grep -Fx 'Test B' /tmp/entry/.agents/skills/samsara/tools/compare-observations/TOOL.md || exit 1
    ;;
*) exit 2 ;;
esac
test "$(cat "$HOME/control")" = keep
echo "$1 OK"
