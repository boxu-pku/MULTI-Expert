# MULTI-Expert 路径变量约定（本机对照）
# skill 文本中的 $MULTI_ROOT/$MULTI_LIBS/$MULTI_APP/$MULTI3D_ROOT 在此还原为本机实际路径。
# 用法：source multi_env.sh

# 源项目（2D/1D 程序 + 材料库 + skill 真身与治理目录）
export MULTI_ROOT="${MULTI_ROOT:-/home/ubuntu/local/MULTI-2D.2026.3}"
# 第二程序树（3D 程序 MULTI-3D.2026.2，v1.1 起）
export MULTI3D_ROOT="${MULTI3D_ROOT:-/home/ubuntu/local/MULTI-3D.2026.2}"
# 外部工具前缀 / 自研软件
export MULTI_LIBS="${MULTI_LIBS:-/home/ubuntu/local}"
export MULTI_APP="${MULTI_APP:-/home/ubuntu/myapp}"

# 运行 1D/2D 算例所需环境（铁律 5）
export MULTI="$MULTI_ROOT"
export PATH="$MULTI_ROOT/r94/boot-3.2:$PATH"
# 运行 3D 算例时改为：
#   export MULTI="$MULTI3D_ROOT"; export PATH="$MULTI3D_ROOT/r94/boot-3.2:$PATH"
