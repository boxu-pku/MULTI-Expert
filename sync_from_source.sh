#!/usr/bin/env bash
# sync_from_source.sh — 把源项目的 MULTI-Expert 增量同步到本镜像仓
#
# 约定（README §5）：源项目是唯一权威，本仓库定期镜像推送。
#   源（真身）                         → 本仓库
#   $MULTI_ROOT/.claude/skills/<name>/ → skills/<name>/
#   $MULTI_ROOT/work/eos_opacity_tools/ → skills/multi-table-tools/tools/   （收编副本；源位置文件不移动）
#   $MULTI_ROOT/agent/                 → agent/
#   $MULTI_ROOT/ 根治理文档 8 份        → docs/
#   $MULTI3D_ROOT/manual_zh/*.pdf      → docs/                              （MULTI-3D 中文手册）
#
# 路径中立化：只对 *.md 做（工具脚本 *.py/*.sh 保留本机默认路径，与 v1.0 打包一致）
#   /home/ubuntu/local/MULTI-3D.2026.2 → $MULTI3D_ROOT
#   /home/ubuntu/local/MULTI-2D.2026.3 → $MULTI_ROOT
#   /home/ubuntu/local                → $MULTI_LIBS
#   /home/ubuntu/myapp                → $MULTI_APP
# 指到 3D 树的锚点本身写成 MULTI-3D.2026.2/<路径>:L<行>（不带 /home/...），不受影响。
#
# 用法：
#   ./sync_from_source.sh             # 同步（结果留在工作区，不自动 commit/push）
#   ./sync_from_source.sh --dry-run   # 只列出将要发生的改动
#   MULTI_ROOT=... MULTI3D_ROOT=... MULTI_LIBS=... MULTI_APP=... ./sync_from_source.sh
set -euo pipefail

PKG="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DRY=0
[[ "${1:-}" == "--dry-run" ]] && DRY=1

SRC_ROOT="${MULTI_ROOT:-/home/ubuntu/local/MULTI-2D.2026.3}"
SRC_3D="${MULTI3D_ROOT:-/home/ubuntu/local/MULTI-3D.2026.2}"
SRC_LIBS="${MULTI_LIBS:-$(dirname "$SRC_ROOT")}"
SRC_APP="${MULTI_APP:-/home/ubuntu/myapp}"

GOV_DOCS=(
  "材料迁移验证规范.md"
  "Hugoniot校验流程.md"
  "MULTI-2D_材料库迁移指南.md"
  "MULTI-2D_材料库清单.md"
  "MULTI-2D_梳理文档.md"
  "Multi_BACK_材料不透明度映射表.md"
  "MULTI_Skill_规划文档.md"
  "WeiKang状态方程表_评估.md"
)

RSYNC_FLAGS=(-a --delete --exclude '__pycache__' --exclude '*.pyc' --exclude '*.bak_*')
(( DRY )) && RSYNC_FLAGS+=(-n --itemize-changes --omit-dir-times)

echo "== 源: $SRC_ROOT  |  3D: $SRC_3D  |  目标: $PKG"
[[ -d "$SRC_ROOT/.claude/skills" ]] || { echo "找不到 $SRC_ROOT/.claude/skills（请设 MULTI_ROOT）" >&2; exit 1; }

# 1. skills 真身（multi-table-tools 的 tools/ 是收编副本，由第 2 步单独同步，这里跳过以免先删后建）
for d in "$SRC_ROOT"/.claude/skills/*/; do
  name="$(basename "$d")"
  echo "-- skills/$name"
  if [[ "$name" == "multi-table-tools" ]]; then
    rsync "${RSYNC_FLAGS[@]}" --exclude '/tools/' "$d" "$PKG/skills/$name/"
  else
    rsync "${RSYNC_FLAGS[@]}" "$d" "$PKG/skills/$name/"
  fi
done
for d in "$PKG"/skills/*/; do
  name="$(basename "$d")"
  [[ -d "$SRC_ROOT/.claude/skills/$name" ]] || echo "!! 本仓库多出的 skill（源项目已无）: $name"
done

# 2. 表工具收编副本
echo "-- skills/multi-table-tools/tools  <- work/eos_opacity_tools"
rsync "${RSYNC_FLAGS[@]}" "$SRC_ROOT/work/eos_opacity_tools/" "$PKG/skills/multi-table-tools/tools/"

# 3. agent 治理目录
echo "-- agent/"
rsync "${RSYNC_FLAGS[@]}" "$SRC_ROOT/agent/" "$PKG/agent/"

# 4. 治理文档 + 中文手册
for f in "${GOV_DOCS[@]}"; do
  echo "-- docs/$f"
  if (( DRY )); then
    # 镜像副本做了路径中立化，比较前先把变量还原成本机路径
    denorm() { sed -e "s|\$MULTI3D_ROOT|$SRC_3D|g" -e "s|\$MULTI_ROOT|$SRC_ROOT|g" -e "s|\$MULTI_LIBS|$SRC_LIBS|g" -e "s|\$MULTI_APP|$SRC_APP|g" "$1"; }
    if ! diff -q <(denorm "$PKG/docs/$f") "$SRC_ROOT/$f" >/dev/null 2>&1; then
      echo "   (有差异: $(diff <(denorm "$PKG/docs/$f") "$SRC_ROOT/$f" | grep -c '^[<>]') 行)"
    fi
  else cp "$SRC_ROOT/$f" "$PKG/docs/$f"; fi
done
if [[ -f "$SRC_3D/manual_zh/MULTI-3D_manual_zh.pdf" ]]; then
  echo "-- docs/MULTI-3D_manual_zh.pdf"
  (( DRY )) || cp "$SRC_3D/manual_zh/MULTI-3D_manual_zh.pdf" "$PKG/docs/"
fi

# 5. 路径中立化（只动 md；只在本仓库内）
(( DRY )) && exit 0
find "$PKG/skills" "$PKG/agent" "$PKG/docs" -type f -name '*.md' -print0 |
  xargs -0 sed -i \
    -e 's|/home/ubuntu/local/MULTI-3D\.2026\.2|$MULTI3D_ROOT|g' \
    -e 's|/home/ubuntu/local/MULTI-2D\.2026\.3|$MULTI_ROOT|g' \
    -e 's|/home/ubuntu/local|$MULTI_LIBS|g' \
    -e 's|/home/ubuntu/myapp|$MULTI_APP|g'
left="$(grep -rIl --include='*.md' -e '/home/ubuntu/local' -e '/home/ubuntu/myapp' "$PKG/skills" "$PKG/agent" "$PKG/docs" | wc -l)"
echo "== 完成。md 中仍含本机路径的文件数: $left（应为 0）"
echo "   下一步：git status 查看改动，确认后 commit + push"
