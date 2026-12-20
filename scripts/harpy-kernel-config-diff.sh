#!/bin/sh
# Compare two Linux kernel .config files without sourcing or executing them.
set -eu

usage() {
    echo "Usage: $0 <debian-config> <harpy-config>" >&2
    exit 2
}

[ "$#" -eq 2 ] || usage
BASE=$1
CANDIDATE=$2
[ -r "$BASE" ] || { echo "Cannot read Debian config: $BASE" >&2; exit 2; }
[ -r "$CANDIDATE" ] || { echo "Cannot read HARPY config: $CANDIDATE" >&2; exit 2; }

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT HUP INT TERM

normalize() {
    awk '
        /^CONFIG_[A-Za-z0-9_]+=/ {
            key=$0
            sub(/=.*/, "", key)
            value=$0
            sub(/^[^=]*=/, "", value)
            print key "=" value
            next
        }
        /^# CONFIG_[A-Za-z0-9_]+ is not set$/ {
            key=$0
            sub(/^# /, "", key)
            sub(/ is not set$/, "", key)
            print key "=n"
        }
    ' "$1" | LC_ALL=C sort -u
}

normalize "$BASE" > "$TMP/base"
normalize "$CANDIDATE" > "$TMP/candidate"

comm -23 "$TMP/candidate" "$TMP/base" > "$TMP/added"
comm -13 "$TMP/candidate" "$TMP/base" > "$TMP/removed"
join -t '=' -j 1 "$TMP/base" "$TMP/candidate" 2>/dev/null \
    | awk -F ' ' '$2 != $3 { print $1 "=" $2 " -> " $3 }' > "$TMP/changed"

# join's default field separator is whitespace; use a deterministic keyed pass
awk -F= '
    FNR==NR { old[$1]=$2; next }
    ($1 in old) && old[$1] != $2 { print $1 "=" old[$1] " -> " $2 }
' "$TMP/base" "$TMP/candidate" > "$TMP/changed"

echo "HARPY KERNEL CONFIGURATION COMPARISON"
printf 'Debian baseline: %s\n' "$BASE"
printf 'HARPY candidate: %s\n' "$CANDIDATE"
printf 'Added symbols:   %s\n' "$(wc -l < "$TMP/added" | tr -d ' ')"
printf 'Removed symbols: %s\n' "$(wc -l < "$TMP/removed" | tr -d ' ')"
printf 'Changed symbols: %s\n' "$(wc -l < "$TMP/changed" | tr -d ' ')"

for section in added removed changed; do
    case "$section" in
        added) file=$TMP/added ;;
        removed) file=$TMP/removed ;;
        changed) file=$TMP/changed ;;
    esac
    if [ -s "$file" ]; then
        printf '\n[%s]\n' "$section"
        cat "$file"
    fi
done

echo
echo "NOTE: differences are informational; this tool does not assess security or compatibility."
