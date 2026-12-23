---
title: GUI 后处理工作流（mpp26_22 + rgl4view 与 26_M3DPPS 工具）
skill: multi-3d-postproc
category: recipes
source_anchors:
  - MULTI-3D.2026.2/r94/CaseManager-1.1/Manager.r:L171-L172
  - MULTI-3D.2026.2/r94/mpp26-2.2/mpp26_22.r:L151-L172
  - MULTI-3D.2026.2/r94/mpp26-2.2/mpp26_data.r:L44-L59
  - MULTI-3D.2026.2/r94/mpp26-2.2/mpp26_launch.r:L1-L48
  - MULTI-3D.2026.2/r94/26_MULTI-3D.1/scripts/install_MULTI-3D.2026.2.sh:L212-L217
  - MULTI-3D_manual_zh.pdf §12.2
doc_ref: "MULTI-3D_manual_zh.pdf §12.2（图形后处理）、§12.3（scanoutput 与 26_M3DPPS）"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - GUI
  - mpp26_22
  - rgl4view
  - X11消息
  - 26_M3DPPS
  - 场景文件
---

# GUI 后处理工作流（mpp26_22 + rgl4view）

> **TL;DR**：MULTI 的 GUI 靠 X11 消息协同：Manager/Table 广播 `selc/selt/selv`，
> mpp26_22 收到后用 mpp26_load_m3d 重读 B 文件生成场景、经 `rgl K` 交给 rgl4view 显示。
> 各窗口必须同时开着；场景文件里写死了 Ramis 机器的算例路径，载入后要重选自己的算例。

## 1. 原理 / 设计动机

GUI 工具是松耦合的独立进程，没有内部 API，靠 X11 广播字符串消息传递"当前算例/时刻/
变量"。这样 Manager、Table、mpp26_22、rgl4view 各自独立编译，也能单独使用；代价是
必须人工保持窗口齐全、消息顺序正确。

## 2. 源码实际实现 / 权威定义

### 2.1 关键位置

| 功能 | 锚点 | 说明 |
|---|---|---|
| Manager 广播 selc | `MULTI-3D.2026.2/r94/CaseManager-1.1/Manager.r:L171-L172` | `msg="selc":data.case; X_Send(msg);` |
| Table 广播 selt（自动跳时刻） | `MULTI-3D.2026.2/r94/m2d_env-1.2/Table.r:L54` | `X_Send("selt":o.time);` |
| Table 手选时刻/变量 | `MULTI-3D.2026.2/r94/m2d_env-1.2/Table.r:L149` 与 `L155` | seltime→selt，selvar→selv（变量名前垫 9 个 \0） |
| mpp26_22 消息接收 | `MULTI-3D.2026.2/r94/mpp26-2.2/mpp26_22.r:L151-L172` | 取 head 4 字符判 selc/selt/selv 后 distribute 重画 |
| mpp26_22 菜单定义 | `MULTI-3D.2026.2/r94/mpp26-2.2/mpp26_22.r:L77-L138` | File/Edit/Elements/Launch 全部菜单项 |
| load 场景 | `MULTI-3D.2026.2/r94/mpp26-2.2/mpp26_22.r:L205-L210` | File→load..，WiFileBull 选文件 |
| new_surface / Camera / Format / Tools / Auto scaling | `MULTI-3D.2026.2/r94/mpp26-2.2/mpp26_22.r:L276`、`L379-L380`、`L411`、`L452`、`L621-L630` | Elements 菜单各回调 |
| 读 B 文件成 solid3d | `MULTI-3D.2026.2/r94/mpp26-2.2/mpp26_data.r:L44-L59` | cn 从 static_cn 展开；按长度分节点/单元量 |
| Launch 菜单与默认程序表 | `MULTI-3D.2026.2/r94/mpp26-2.2/mpp26_launch.r:L1-L48` | 默认注册 rgl4view/ColorScaleEdit/Manager2015/Printer/Table |
| 安装 Launch 表 | `MULTI-3D.2026.2/r94/26_MULTI-3D.1/scripts/install_MULTI-3D.2026.2.sh:L184-L185` | 往 Manager2015.programs 插入 mpp26_22、scanoutput |
| 安装场景文件 | `MULTI-3D.2026.2/r94/26_MULTI-3D.1/scripts/install_MULTI-3D.2026.2.sh:L212-L217` | 首次安装复制到 work/mpp26_procedures |

### 2.2 核心代码/格式片段

mpp26_load_m3d 把 B 文件读成 solid3d：cn 成员若为文件名则展开；变量按长度归入
cell 或 node（长度=cn/4 为单元量、=r/3 为节点量），其余成员丢弃：

```
# MULTI-3D.2026.2/r94/mpp26-2.2/mpp26_data.r:L54-L59
   nc              = round(#(solid3d.cn)/4);
   nn              = round(#(solid3d.r)/3);
   names           = r94_name(state#1);
   for(i=1;i<=#names;i=i+1){
      size=#(state#(i+1));
      if(size==nc|size==nn)putvar(solid3d,state,state#1#i);
   } 
```

## 3. 要点速查

- **消息语义**：`selc<算例路径>`（选算例）、`selt<时间文本>`（选时刻）、
  `selv\0...\0<变量名>`（选变量，名字前有 9 个 \0 垫底，mpp26_22 从第 14 字符起取）。
- **mpp26_22 菜单**（菜单名逐字取自源码 MULTI-3D.2026.2/r94/mpp26-2.2/mpp26_22.r:L88-L138，**未实际点击验证**）：
  File（save as../load../append../exit）、Edit（new surface、label../enable/disable/
  delete/copy/paste）、Elements（zones..、surface definition..、color scale..、
  surface render..、reflections..、limits..、Camera..、Format..、Auto scaling、
  Tools..）、Launch。
- **工作目录**：mpp26_22 在启动目录读写 `mpp26_data/default` 或 `default.mpp26`
  （配置自动保存，MULTI-3D.2026.2/r94/mpp26-2.2/mpp26_22.r:L87-L88）。场景文件在
  `$MULTI3D_ROOT/work/mpp26_procedures/`（实测存在 16 个二进制文件）。

## 4. 典型用法：操作步骤（手册 §12.2.2）

1. Manager2015：Launch → `mpp26_22`（首次自动编译）；再 Launch →
   `Multi2D_times_and_variables`（即 Table 窗口）。
2. mpp26_22：File → `load ..`，进 `mpp26_procedures/` 选场景（如 `T_spherical`），Close。
3. mpp26_22：Launch → `rgl4view`，打开三维显示窗。
4. Manager2015 单击算例 → Table 列出时刻；单击时刻（如 6e-09）、Variables 菜单选变量
   （T）→ 三维窗显示该场。
5. Elements 菜单调整：表面定义（对称面/外表面/切面）、色标（线性/对数、*.cs 色表）、
   渲染、reflections（把 1/48 对称块镜像成整靶）、Camera、limits、Auto scaling。
6. 导出：rgl4view 的 file 菜单选 Postscript，由虚拟打印机 Printer 接收保存（手册 §12.2.2）。

**这些窗口要同时开着**：消息是即发即收的广播，Table 没开就没人发 selt/selv
（手册 §12.2.1）。

场景文件写死了作者机器的算例路径：对 work/mpp26_procedures/T_spherical 运行
`strings` 实测到 `/home/carlos/multi/cases/M3D_spherical_MG_130k`、时刻 `6e-09`——
载入后必须在 Manager2015 重新选自己的算例。

## 5. 26_M3DPPS 工具表（表头行号取自各 .r 文件）

| 程序/入口 | 文档锚点 | 功能 |
|---|---|---|
| scanoutput | `MULTI-3D.2026.2/r94/26_M3DPPS/scanoutput.r:L2-L14` | output.csv 交互画曲线；valid_steps（L273）实现"每步号取最后"剔除重试步 |
| core_evolution | `MULTI-3D.2026.2/r94/26_M3DPPS/core_evolution.r:L2-L19` | 内爆轨迹 r(i,t)；依赖 solid3d.layersF/layersA/sangle |
| generate_2d_case | `MULTI-3D.2026.2/r94/26_M3DPPS/generate_2d_case.r:L2-L20` | 场投影到 x=0 / x=y / 八面体三面拼合，生成可被 2D mpp22 观看的算例 |
| get_external_TR_NIF | `MULTI-3D.2026.2/r94/26_M3DPPS/get_external_RT.r:L2-L16` | 由 radpow 反推腔外 Tr；LEH 半径硬编码 0.160 cm |
| get_internal_TR_NIF/octo | `MULTI-3D.2026.2/r94/26_M3DPPS/get_internal_TR.r:L2-L12`、`L50-L60` | 腔内随机点平均 Tr（NIF: 0.15–0.25 cm 20 点；octo: 0.25–0.45 cm 10 点） |
| symmetry_analysis_NIF/spherical | `MULTI-3D.2026.2/r94/26_M3DPPS/symmetry_anlysis.r:L2-L24` | 界面球谐分解的对称性分析（注意文件名拼作 anlysis） |

除 scanoutput 在 Manager 的 Launch 表里外，其余入口需在
`$MULTI3D_ROOT/r94/26_M3DPPS` 中 `x.2.build <入口名>` 编译；
多数工具把当前算例名记在 `work/kase` 文件传递（`MULTI-3D.2026.2/r94/26_M3DPPS/scanoutput.r:L127`、`MULTI-3D.2026.2/r94/26_M3DPPS/generate_2d_case.r:L148`
写入，`MULTI-3D.2026.2/r94/26_M3DPPS/get_external_RT.r:L22` 读取）。

## 6. 常见错误

| 错误信息 | 原因 | 修复 |
|---|---|---|
| 三维窗不更新 | Table/Manager 窗口没开，或消息没发 | 按上面顺序把窗口开全，重新点选时刻与变量 |
| mpp26_22 显示的场不对 | 场景文件带着 Ramis 的算例路径 | load 场景后重新在 Manager 选择算例 |
| rgl4view 没起来 | mpp26.programs 缺条目 | Launch → Edit program list... 补 `rgl4view rgl4view rgl-4.0` |
| core_evolution 报找不到算例 | work/kase 是别的算例 | 先用 scanoutput/generate_2d_case 选一次算例 |

## 7. 已知陷阱 / 与文档的差异

- GUI 全链路（菜单点击顺序、窗口布局）未在本机实际点击复现；以上菜单文字与消息格式
  均逐字取自源码，标注"未实际点击验证"的部分以此为准。
- agent/pitfalls/m3d-ktag-stale-blocks-manager.md（ktag 残留导致 Manager 拒绝运行，
  与本工作流的 RUN 环节相关）。

## 8. 延伸阅读

- 相关条目：`overview.md`（输出文件）、`data_formats.md`（B 文件格式）、`python_recipes.md`
- 手册：MULTI-3D_manual_zh.pdf §12.2、§12.3；mpp26 原版手册
  `MULTI-3D.2026.2/r94/mpp26-2.2/doc/2012_mpp26_manual.tex`

## 9. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（全部菜单/消息锚点经 sed 核对） | claude |
