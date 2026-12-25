#!/usr/bin/env bash
# Install the humanizer writing skill.
# Usage: ./install.sh claude|codex|gemini|all        installs for every project
#        ./install.sh cursor|copilot [project-dir]   installs into one project
set -euo pipefail
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NAME="humanizer-writing-skill"

usage() { sed -n '2,4p' "${BASH_SOURCE[0]}" | sed 's/^# //'; exit 1; }

copy_to() {
  local dest="$1/$NAME"
  if [ -e "$dest" ]; then
    local backup="$1-backups/$NAME-$(date +%Y%m%d%H%M%S)"
    mkdir -p "$1-backups"
    mv "$dest" "$backup"
    echo "Moved your old copy to $backup"
  fi
  mkdir -p "$dest"
  cp -R "$SRC/SKILL.md" "$SRC/LICENSE" "$SRC/references" "$SRC/scripts" "$dest/"
  echo "Installed to $dest"
}

project_dir() {
  local dir="${1:-$PWD}"
  [ -d "$dir" ] || { echo "No such folder: $dir" >&2; exit 1; }
  (cd "$dir" && pwd)
}

case "${1:-}" in
  claude) copy_to "$HOME/.claude/skills" ;;
  codex)  copy_to "$HOME/.agents/skills"; copy_to "$HOME/.codex/skills" ;;
  gemini) copy_to "$HOME/.gemini/skills" ;;
  all)
    copy_to "$HOME/.claude/skills"
    copy_to "$HOME/.agents/skills"
    copy_to "$HOME/.codex/skills"
    copy_to "$HOME/.gemini/skills" ;;
  cursor)
    dir="$(project_dir "${2:-}")"; out="$dir/.cursor/rules/humanizer.mdc"
    [ -e "$out" ] && { echo "$out already exists, so nothing was changed." >&2; exit 1; }
    mkdir -p "$(dirname "$out")"
    { printf -- '---\ndescription: Rewrite or draft essays, emails and other prose in simple, natural language without signs of AI writing\nglobs:\nalwaysApply: false\n---\n\n'; cat "$SRC/prompt.md"; } > "$out"
    echo "Installed to $out" ;;
  copilot)
    dir="$(project_dir "${2:-}")"; out="$dir/.github/copilot-instructions.md"
    if [ -e "$out" ] && grep -q "Humanizer writing rules" "$out"; then
      echo "Already installed in $out"; exit 0
    fi
    mkdir -p "$(dirname "$out")"
    { printf '\n## Humanizer writing rules\n\nUse these only when asked to write or rewrite prose such as essays, emails and docs. Do not use them for code.\n\n'; cat "$SRC/prompt.md"; } >> "$out"
    echo "Added to $out" ;;
  *) usage ;;
esac
