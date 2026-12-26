#!/bin/sh
# Which projects share one Claude Code memory? It only reads.
config="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"; tab="$(printf '\t')"
grep -rhoE '"cwd":"[^"]+"' "$config/projects" --include='*.jsonl' | sort -u | cut -d'"' -f4 | while read -r dir; do
  repo="$(git -C "$dir" rev-parse --path-format=absolute --git-common-dir 2>/dev/null)"
  repo="${repo%/.git}"; repo="${repo:-$dir}"
  printf '%s\t%s\n' "$(printf %s "$repo" | sed 's/[^A-Za-z0-9]/-/g')" "$repo"
done | sort -u | while IFS="$tab" read -r name path; do
  if [ "$name" != "$last" ]; then last="$name"; first="$path"; continue; fi
  [ -n "$first" ] && printf '\nOne memory for:\n  %s\n' "$first"; first=
  printf '  %s\n' "$path"
done
