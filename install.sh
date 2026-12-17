#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC_SKILLS="$SCRIPT_DIR/skills"
TARGET_DIR="${TARGET_DIR:-$HOME/.agents/skills}"
MIRROR_CLAUDE=false

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dir)
      TARGET_DIR="$2"
      shift 2
      ;;
    --claude)
      MIRROR_CLAUDE=true
      shift
      ;;
    -h|--help)
      cat <<'USAGE'
Usage: bash install.sh [--dir <path>] [--claude]

Options:
  --dir <path>   Target skills directory (default: $HOME/.agents/skills)
  --claude       Also mirror skills to $HOME/.claude/skills (if not symlinks)
  -h, --help     Show this help
USAGE
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 1
      ;;
  esac
done

install_to_dir() {
  local dest="$1"
  mkdir -p "$dest"
  local count=0
  for skill_path in "$SRC_SKILLS"/*; do
    [[ -d "$skill_path" ]] || continue
    local name
    name="$(basename "$skill_path")"
    local dst_path="$dest/$name"
    mkdir -p "$dst_path"

    # Copy files while NEVER overwriting existing user .env files
    if command -v rsync >/dev/null 2>&1; then
      rsync -a --exclude='*.env' --exclude='__pycache__' --exclude='*.pyc' --exclude='.DS_Store' \
        "$skill_path/" "$dst_path/"
      # Ensure *.env.example are always copied
      find "$skill_path" -name '*.env.example' -print0 | while IFS= read -r -d '' ex; do
        local rel="${ex#"$skill_path/"}"
        mkdir -p "$dst_path/$(dirname "$rel")"
        cp "$ex" "$dst_path/$rel"
      done
    else
      (cd "$skill_path" && find . -type f ! -name '*.env' ! -name '*.pyc' ! -name '.DS_Store' ! -path '*/__pycache__/*' -print0) | while IFS= read -r -d '' rel; do
        rel="${rel#./}"
        mkdir -p "$dst_path/$(dirname "$rel")"
        cp "$skill_path/$rel" "$dst_path/$rel"
      done
    fi

    if [[ ! -f "$dst_path/SKILL.md" ]]; then
      echo "ERROR: Missing SKILL.md in $dst_path" >&2
      exit 1
    fi
    count=$((count + 1))
    echo "  ✅ $name -> $dst_path"
  done
  echo "Installed $count skills into $dest"
}

echo "Installing Antigravity skills from $SRC_SKILLS..."
install_to_dir "$TARGET_DIR"

if [[ "$MIRROR_CLAUDE" == "true" ]]; then
  CLAUDE_DIR="$HOME/.claude/skills"
  echo "Mirroring to $CLAUDE_DIR..."
  install_to_dir "$CLAUDE_DIR"
fi

echo ""
echo "Next steps (if you use local flow2api / vids2api scripts):"
echo "  1. Copy skills/flow2api-media/scripts/f2a.env.example -> f2a.env (and fill your keys)"
echo "  2. Copy skills/flow2api-media/scripts/vids.env.example -> vids.env (and fill your token)"
echo "  3. Replace <YOUR_ELEVENLABS_VOICE_ID> and <your-google-account> when configuring your own voice/account."
