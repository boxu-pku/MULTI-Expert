#!/bin/bash
# run_3d_case.sh — 跑一个 MULTI-3D 算例的完整示例（环境 → 检查 → RUN → 等待 → 判读 → 报告）
# 用法:   bash run_3d_case.sh <算例目录> [最长等待秒数]
# 例:     bash run_3d_case.sh /home/ubuntu/local/MULTI-3D.2026.2/cases/M3D_spherical_1G_25k 7200
# 注意:
#   * 算例已在跑（ktag 或有同目录 multi3d 进程）时拒绝启动；
#   * 等待用轮询 ktag，超时则留着后台运行并提示；
#   * 停止运行时不要 pkill -x multi3d（会误杀其它算例）——按 PID + /proc/PID/cwd，
#     见 agent/pitfalls/pkill-pattern-kills-other-case-runs.md。
#   * 本脚本只是示例，首次使用请先在小算例（M3D_spherical_turbo）上人工走一遍。
set -u
MULTI3D=${MULTI3D:-/home/ubuntu/local/MULTI-3D.2026.2}
export MULTI=$MULTI3D
export PATH=$PATH:$MULTI/r94/boot-3.2:.

CASE="${1:?用法: bash run_3d_case.sh <算例目录> [最长等待秒数]}"
TIMEOUT="${2:-7200}"                       # 默认最长等 2 h
name=$(basename "$CASE")

[ -f "$CASE/RUN" ] || { echo "!! $CASE 里没有 RUN —— 这不是 3D 算例目录"; exit 1; }

# --- 1. 跑前检查：ktag 与进程 -------------------------------------------------
busy=""
for p in $(pgrep -x multi3d); do
    [ "$(readlink /proc/$p/cwd)" = "$CASE" ] && busy="$busy $p"
done
if [ -n "$busy" ]; then
    echo "!! $name 正在运行（PID:$busy），先 monitoring_restart.md §5 停止或等待"; exit 1
fi
[ -f "$CASE/ktag" ] && {
    echo "清理异常残留 ktag（确认无进程后删除）"; rm -f "$CASE/ktag"
}

# --- 2. 启动（RUN 内部：x.2.library 约 6 s + x.2.build multi3d + nohup 后台） ---
cd "$CASE" || exit 1
echo "== 启动 $name  $(date +%T) =="
./RUN > /tmp/run_3d_${name}.log 2>&1       # 编译输出存 /tmp，不刷屏
sleep 5
if [ ! -f ktag ]; then
    echo "!! 启动后 ktag 未出现——可能编译失败，查看 /tmp/run_3d_${name}.log 与 klog:"
    tail -20 /tmp/run_3d_${name}.log; tail -5 klog 2>/dev/null; exit 1
fi

# --- 3. 等待（轮询 ktag；时长估算见 recipes/batch_run.md §4） -------------------
waited=0
while [ -f ktag ] && [ $waited -lt $TIMEOUT ]; do
    sleep 10; waited=$((waited+10))
    if [ $((waited % 300)) -eq 0 ]; then
        printf "  [%4ds] %s | %s\n" "$waited" "$(tail -1 output.csv 2>/dev/null)" \
               "$(ls B* 2>/dev/null | wc -l) 帧"
    fi
done
if [ -f ktag ]; then
    echo "!! 等待 ${TIMEOUT}s 超时，算例仍在后台运行。观察命令："
    echo "   tail -f $CASE/output"
    exit 2
fi

# --- 4. 判读与报告 -------------------------------------------------------------
echo "== 结束  $(date +%T)，等待 ${waited}s =="
term=$(grep -c "rem              = terminated" output)
mem=$(grep "Allocated memory" output | tail -1)
crash=$(grep -c "CRASH BY" output)
echo "terminated 块: $term | CRASH BY: $crash | $mem"
echo "最后一步: $(tail -1 output.csv)"
[ -f cputime ] && echo "cputime: $(cat cputime)"
[ -f INFO.summary ] && grep -E "Total CPU|radia|hydro|laser|ale" INFO.summary
if [ "$term" -ge 1 ] && echo "$mem" | grep -q "=0$"; then
    echo "== $name 正常结束 =="
    exit 0
fi
echo "!! 未检测到正常结束标志 —— 按 knowledge/troubleshooting.md 排错"
exit 3
