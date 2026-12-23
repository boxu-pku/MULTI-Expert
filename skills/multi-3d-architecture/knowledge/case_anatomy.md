---
title: 3D 算例解剖：目录文件、User.r 入口与 state/thermo 结构
skill: multi-3d-architecture
category: internals
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/User.r:L45-L64
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newstate.r:L5-L26
  - MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L63-L103
  - MULTI-3D.2026.2/r94/25_dt_engine/STEP2025.r:L1-L62
doc_ref: "MULTI-3D_manual_zh.pdf §4"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - 算例
  - User.r
  - state
  - thermo
  - specs
---

# 3D 算例解剖：目录文件、User.r 入口与 state/thermo 结构

> **TL;DR**：每个 M3D_* 算例 = 1 个入口 User.r + 19 个职责单一的 .r 文件。User.r 把 8 个控制参数和
> 8 个回调装进 `specs` 交给引擎；状态在 `state`（引擎只搬运不解读），派生量在 `thermo`，可复用的
> 大结构挂在 `specs` 上按 gridid 重建。以 M3D_spherical_MG_25k 为标本。

## 1. 原理 / 设计动机

引擎 `MULTI2025` 对物理一无所知，只认识"状态"。因此算例必须提供：初始状态（newstate）、一步物理
（compute）、派生量（thermo）、步长建议（nextdt）、段末重映（project）与两个输出回调；引擎通过
`exec(函数名(参数个数), [参数列表])` 动态调度（手册 §4.2）。读源码时按"回调契约"跳转即可。

## 2. 源码实际实现 / 权威定义

### 2.1 关键位置

| 文件 | 职责 | 锚点 |
|---|---|---|
| `RUN` / `DEPENDENCES` / `FILELIST` | 编译运行脚本 / 8 个依赖模块 / 保留清单 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/FILELIST:L1-L5` |
| `cmp_r` | 与开发母本比对的命令：`diff $1 ../H_Pro018a/$1` | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/cmp_r:L1` |
| `User.r` | 入口 `multi3d()`：ctrl 装配 L45-L59、specs L60-L64、`cpu(*)` L70 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/User.r:L6-L72` |
| `parameters.r` | 全部可调数值参数 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/parameters.r:L9-L139` |
| `newstate.r` | state 结构定义 + 初始状态 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newstate.r:L5-L26` |
| `thermo.r` | 派生量（压力/密度/声速/热导率） | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/thermo.r:L102-L116` |
| `compute.r` | 一步物理（含局部 hydro/heat/ssi） | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L16-L134` |
| `nextdt.r` | 下一步长建议（dtA/dtB 取小） | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/nextdt.r:L14-L74` |
| `project.r` / `newgrid.r` | ALE 重映 / 新网格坐标 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/project.r:L11-L46` |
| `ascii_output.r` / `binary_output.r` | 每步诊断 + output.csv / B<时间> 场数据 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/ascii_output.r:L21-L28` |
| `Laser.r` / `beams_hybrid.r` / `beams_NIF.r` | 激光追踪拓扑 / 两套光束配置 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/Laser.r:L5-L69` |
| `grid_hybrid.r` / `grid_NIF.r` / `newgrid.r` | 网格生成（solid3dA/B） | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/grid_hybrid.r:L89-L105` |
| `new_hydro.r` / `material.r` | 流体拓扑与边界 / 材料与表加载 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/new_hydro.r:L44-L68` |
| `radia.r` / `radia_std.r` | 多群辐射主控 / 单方向扫掠 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L172-L187` |
| `cpu.r` | 分项计时，结束时写 INFO.summary | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/cpu.r:L4-L25` |

### 2.2 核心代码/格式片段

```r94
# MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/User.r:L45-L59
   ctrl = struct();
   struct(ctrl, <ntrymax>,       4);
   struct(ctrl, <nrestart>,      4);
   struct(ctrl, <nsteps>,        10);
   struct(ctrl, <dtfactor>,      sqrt(0.5));
   struct(ctrl, <twice>,         0);
   struct(ctrl, <segflag>,       1);
   struct(ctrl, <step>,          'STEP2025(4)');
   struct(ctrl, <newstate>,      'newstate(1)');
   struct(ctrl, <nextdt>,        'nextdt(5)');
   struct(ctrl, <project>,       'project(2)');
   struct(ctrl, <compute>,       'compute(4)');
   struct(ctrl, <thermo>,        'thermo(2)');
   struct(ctrl, <ascii_output>,  'ascii_output(7)');
   struct(ctrl, <binary_output>, 'binary_output(6)');
```
引号里的数字是参数个数，`exec()` 按它校验调用（手册 §4.2）。

## 3. 要点速查

**ctrl 成员**（含义以引擎文档 `MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L63-L103` 为准）：
nsteps=10、ntrymax=4、nrestart=4、dtfactor=√0.5、twice=0（双步长参考解）、segflag（段首标志）、
step/newstate/nextdt/project/compute/thermo/ascii_output/binary_output 回调。

**state 字段**（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newstate.r:L5-L26`，逐字段注释见源码）：gclass（几何类）、step/time/dt/ntry（引擎管理）、
cn（4×单元数连接）、r/v（3×节点数坐标/速度）、planes（对称面系数）、mat（材料列表）、mass（各材料单元质量）、
te/tr/ge（节点电子/辐射温度、鬼能量）、ei（单元内能）、depo/int（激光沉积/强度）、gridid（1=solid3dA，2=solid3dB）。

**thermo 成员**（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/thermo.r:L102-L116`）：mc/mn/vol/rho、te（单元温度=4 节点平均）、press/energy/c2/Cc/Cn
（质量加权混合）、ne/zeff、kappa（`r24_heat_kappa_001`）；算法：节点质量 L38-L42、体积/密度 L48-L49、
材料循环 L63-L80、归一化 L86-L89、热导率 L95-L96。

**specs 上的私有数据**（手册 §4.6）：specs.hydro（拓扑+边界，`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/new_hydro.r:L16-L23` 随 gridid 变化重建）、
specs.ray_data（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/Laser.r:L11-L13` 随 gridid 重建）与 specs.laser（光束，`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/Laser.r:L56-L64` 只建一次）、
specs.radia（镜像整球的 block3d，`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/radia.r:L11-L13` 随 gridid 重建）、specs.thermo（段内复用）。
specs 不进状态文件，续算时自动按需重建——这也是续算"无额外处理"的原因。

**回调契约**（权威定义 `MULTI-3D.2026.2/r94/25_dt_engine/STEP2025.r:L1-L62` 与 `MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L85-L103`）：

| 回调 | 参数 | 返回 |
|---|---|---|
| newstate | specs | 初始 state |
| thermo | specs, state | thermo 结构 |
| compute | specs, state, thermo, dt | res.code 0/1/2 + res.state + 诊断量 |
| nextdt | specs, dt, state0, state1, state2 | 新步长；≤0 判段失败 |
| project | specs, state | 重映后的 state |
| ascii_output | specs, res, mode, state1, thermo1, state2, thermo2 | 无（打印+csv） |
| binary_output | 同上（无 mode） | 无（写 B<时间>） |

**newstate 初始条件**：选靶型 L49-L62（master=<NIF>→grid_NIF+sec45+zLEH=0.562；hybrid→grid_hybrid+octa
+zLEH=0.530）；对称面 L95-L114（octa=[1:0:0:0, -a:a:0:0, 0:-a:a:0]，sec45=[1:0:0:0, -a:a:0:0, 0:0:1:0]，
a=1/√2）；密度 L127-L131；LEH 窗口补气 L137-L151（zLEH±0.1 且 rc<0.155 处 rho3+5e-4）；W 掺杂层
L157-L167（0.1058<rc<0.1073，rho=0.29）；材料列表与质量 L175-L178。

**区域编号表**（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/newstate.r:L120-L132` 注释 + 赋值）：

| 区域 | 内容 | 密度 g/cm3 | 材料（以 L175-L176 列表为准） |
|---|---|---|---|
| 1 | 靶丸充气 | 4.5e-4 | DT |
| 2 | DT 冰 | 0.25 | DT（与 1 并入 mass#1） |
| 3 | 烧蚀层 | 3.51535 | HDC |
| 4 | 腔填充 He | 3e-4 | He |
| 5 | 腔壁（注释写 Au，实为 U） | 19.05 | U |
| 6 | W 掺杂（叠加在区域 3 上） | 0.29 | W |

**十算例差异**（2026-12-22 md5 全量核实）：User/thermo/compute/nextdt/project/ascii_output/binary_output/
newgrid/new_hydro/radia_std/cpu 这 11 个 .r 文件加 RUN、DEPENDENCES 在十算例逐字一致；parameters.r、
grid_*.r、beams_*.r 各不相同（分辨率/能量/群数）；newstate.r/Laser.r/material.r/radia.r 存在两个变体——
M3D_NIF_MG_25k/140k/316k 用去掉 master 分支的特化版（radia.r 多 `eps^expo` 折减，parameters.r 相应多
`expo`），其余七个算例（含 NIF_turbo）用带分支版。

## 4. 典型用法

```bash
cd $MULTI3D_ROOT/cases/M3D_spherical_MG_25k
./RUN                       # 编译并后台运行
grep -c "CRASH BY" output   # 失败步计数（引擎自动重试，见 dt_engine.md）
```

## 5. 与其他部分的耦合

| 方向 | 关联部分 | 关系 |
|---|---|---|
| 上游 | 25_dt_engine | 消费 ctrl 回调名，写/读 RESTART 状态链 |
| 下游 | 25_grid3d、26_corekit、26_Radia、ray-2.2、heat-1.0 | 网格、流体/物态、辐射、激光、热传导库函数 |
| 平行 | multi_data-2.3 | binary_output 写 B<时间>（m2d 格式，供 mpp26） |

## 6. 常见错误

| 错误信息 | 原因 | 修复 |
|---|---|---|
| `invalid value of specs.param.master` | master 既非 <NIF> 也非 <hybrid> | 改 parameters.r 的 master 行 |
| 回调参数个数不匹配的难懂报错 | 'nextdt(5)' 里数字与定义参数数不一致 | 保持与源码一致 |

## 7. 已知陷阱 / 与文档的差异

- `agent/pitfalls/m3d-newstate-comment-au-vs-uranium.md`（注释 Au vs 材料 U）。
- `agent/pitfalls/m3d-parameters-duplicate-assignments.md`（dtinit/dtfactor 双重赋值）。
- 手册 §4.1/§13.4 称十算例"只差三处"，实际另有 4 个文件的双变体现象（见 §3 末条）。

## 8. 延伸阅读

- 相关条目：`knowledge/dt_engine.md`（回调的引擎侧）、`knowledge/grid_symmetry.md`（grid_*.r 细节）
- 手册：§4 全章、§5（compute 内部）、§10（parameters 逐项）

## 9. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建 | claude |
