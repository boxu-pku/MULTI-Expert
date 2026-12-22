---
title: 算例运行类踩坑集（multi-case-runner 摘要索引）
skill: multi-case-runner
category: pitfalls
source_anchors:
  - MULTI-2D_梳理文档.md §12
  - agent/pitfalls/
doc_ref: "MULTI-2D_梳理文档.md §12"
created: 2026-08-11
last_verified: 2026-08-11
verifier: claude
status: stable
tags:
  - 踩坑
  - 运行
  - 索引
---

# 算例运行类踩坑集

| 现象 | 根因 | 处理 | 档案 |
|---|---|---|---|
| `x.2.*: command not found` | MULTI/PATH 未设 | export MULTI + PATH | `knowledge/run_protocol.md §1` |
| ktag 一直在 | 异常退出残留 | ps 确认无进程后 rm ktag | `MULTI-2D_梳理文档.md §12` |
| 1D 编译报 tables 找不到 | tables 软链失效 | 重跑 RUN（自动重建软链） | `knowledge/overview.md §2` |
| 能量误差超 1e-6 | 表越界（Kr 固体密度/Diamond 类） | 查表覆盖，改算例设计 | `agent/pitfalls/gas-vs-solid-case-density.md`、`eos-density-range-limit.md` |
| 群数比源表少 | 退化子表截断 | drop_degenerate_groups 后重迁 | `agent/pitfalls/degenerate-opacity-group.md` |
| 压强量级错（Pe≈0） | 表单位错 | 与源表对照；重迁移 | `agent/pitfalls/pressure-unit-confusion.md` |
| `more than 32 time step reductions`（2D） | 子步持续失败 | 查 output 定位子步 | `r94/m2d-core-9.1/M20_Step.r:L132` |
| 误清 validation_cases | 把验收产物当残留 | **禁止 CLEAR**；已被删则从 git/备份恢复 | `材料迁移验证规范.md §E` |
| fort.12/tables 是软链被当产物删 | 软链属性 | 重跑 RUN 重建 | `knowledge/overview.md §2` |
| 2D 激光靶轴心偏快/侧缘过驱动（m2d-5.1 MultiLoop） | Al 前表面压在域边界、冕区截断；光斑边缘角部泄流使 IB 沉积加深 | 冕区外留 ≥400 µm；固定密度面吸收（ρ>0.31，φ>10） | `agent/pitfalls/m2d51-truncated-corona-and-side-channel.md`、`m2d51-laser-spot-edge-venting.md` |
| 2D 侧向卸载扇在激波入射前就出现 | 推层与样品同径→推层侧缘提前卸载；或侧面气垫/温启动预卸载 | 推层延伸出样品边缘 ≥300 µm（`--mode wide`）；入射后首帧查前沿滞后剖面 | `agent/pitfalls/m2d51-pusher-same-radius-pre-release.md` |
| 2D 材料界面被抹宽几十 µm、波后态偏离 Hugoniot | 固定网格一阶欧拉重映：D≈uΔx/2，宽 2.56√(2Dt)，与 Δt 无关 | 细化 Δx；支撑态只取纯材料单元；交付声明 | `agent/pitfalls/m2d51-eulerian-remap-interface-diffusion.md` |
| 衰减激波轨迹标定后段残差消不掉 | 入射 3 ns 后的驱动对前沿无响应（追赶延迟），无"只动晚段"杠杆；Newton 大步过冲 | 两个实测波形取几何中点（割线）+ 幅度微调；早 knot 冻结 | `agent/pitfalls/decaying-shock-drive-calibration-no-late-lever.md` |
| 2D 侧向卸载扇头速度对不上 √(Cs²−(Us−up)²)、阈值一换数就变 | 有限阈值的弯曲头滞后于运动学声学头；野点带跑最小二乘；轴心参考被扇尾污染 | 声学头用波后 v_r 起始；弯曲头多阈值 + Theil–Sen；轴心参考取 r<120 | `agent/pitfalls/release-fan-head-two-definitions.md` |
| 2D 想看自由面外侧（加域内真空填充区）→ 输运状态数 1e75、dt 塔到 1e-25、NaN | 重映带进填充区的微量冷致密物质按质量占优变成"Al"：不透明 + 热容极小，吸邻居辐射超钳位进幽灵能量 | 侧缘开放边界（羽流出域）；或外侧用 1e-3 g/cc 轻气体代替真空 | `agent/pitfalls/m2d51-dense-release-into-in-domain-vacuum.md` |
| 2D 激光算例每步很慢 | 光线追踪 0.17 ms/条·步 | 光线数按预算定（600 条），靠时间平均 | `agent/pitfalls/m2d51-ray-tracing-cost-stratified.md` |
| 2D 推层比样品宽时样品侧面外侧不是真空 | 推层后缘羽流（45–65 µm/ns）先于激波包住侧表面：激波前侧向预压缩 0.3–0.9 Mbar，激波后边缘对着 0.3–4 Mbar 膨胀 | 扇指标失效；问清真实靶装配；边界线用分密度 ρ·f≥1 g/cc 而非质量分数 | `agent/pitfalls/m2d51-wide-pusher-plume-wraps-sample.md` |
| 2D 结果图区域标注压线/出轴/图例出画布 | 文字框取法（Annotation 含箭头）、2 顶点线漏检、dpi 不一致、图例宽度没量 | 按数据放置+数值审计（euler_maps.audit），EULER_DEBUG 看丢弃原因 | `agent/pitfalls/matplotlib-data-driven-labels-audit.md` |
| 2D 侧向卸载"声学头"比表动理学慢 10–20% | 波头不是锐面：v_r 先指数增长再线性，阈值口径（v_r>0.2、ΔP、前沿滞后）系统性落后且越深越落后 | 用 v_r 零幅起点（噪声 0.007 km/s）；避开近界面瞬态；细网格 14.6 对表 14.0 | `agent/pitfalls/release-head-not-sharp-threshold-lag.md` |
| 2D 逐帧动画合成失败（PIL `images do not match`）或末帧标记被窗口切掉 | 每帧 `bbox_inches="tight"` 画布随标题宽度变；窗口没罩住轨迹终点；片头静止帧 | 所有帧用同一个固定 Bbox（各帧紧致框的并集）；定窗口前读轨迹首末值；从事件前 <1 ns 起播；内置文字重叠审计 | `agent/pitfalls/matplotlib-animation-frames-fixed-canvas.md` |

| IEOS 等熵卸载 Cs(P) 零压端出现假平台/假零压态 | 积分尚未到 P=0；np.interp 对定义域外查询静默夹到最低正压端点 | 积分到表覆盖的绝对低密度并在首个 P≤0 停止；范围外查询直接报错；检查 min(P)=0 与能量网格 | `agent/pitfalls/ieos-isentropic-release-p0-resampling.md` |

| Li-2018 的 3° 阈值头轨迹拟合出荒谬速度或固定网格深度 | 漏掉 fan.py 的 x_b=min(x_b,x_h)；把第一次低于阈值当 deepest；额外筛掉负滞后；原始交叉点逐帧跳变 | 取最深仍 θ≥θc 并 cap 到声学头，不做滞后符号筛选；raw 与 5 帧滚动中位拟合并列 | `agent/pitfalls/release-front-angle-threshold-deepest-crossing.md` |

## 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-08-11 | 初始创建 | claude |
| 2026-12-02 | 增补 m2d-5.1 MultiLoop 五条（247R 重做战役） | claude |
| 2026-12-02 | 增补两条：宽推层羽流包住样品侧面、图内标注按数据放置与审计 | claude |
| 2026-12-03 | 增补：卸载波头阈值口径伪慢 | claude |
| 2026-12-03 | 增补：逐帧动画固定画布（PIL images do not match / 窗口罩不住轨迹） | claude |
| 2026-12-04 | 增补：IEOS 等熵卸载零压重采样必须检查是否真正到达 P=0 | claude |
| 2026-12-04 | 增补：Li-2018 的 3° 阈值头取 deepest + acoustic cap，原始跳变需时间稳健化；Cs(P) 用累积轨迹拟合，避免局部斜率噪声 | claude |
