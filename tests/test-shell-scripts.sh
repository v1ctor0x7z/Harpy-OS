#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
count=0
while IFS= read -r -d '' file; do
    case "$(head -n 1 "$file")" in
        '#!/bin/sh'*) sh -n "$file" ;;
        '#!/bin/bash'*|'#!/usr/bin/env bash'*) bash -n "$file" ;;
        *) continue ;;
    esac
    printf '[PASS] %s\n' "$file"
    count=$((count + 1))
done < <(find scripts tests config/hooks config/includes.chroot/usr hde/data -type f -print0)
echo "Validated $count shell script(s)."
