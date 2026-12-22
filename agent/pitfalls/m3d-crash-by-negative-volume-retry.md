---
title: "3D 日志里的 CRASH BY / negative volume 不是致命错误：引擎会自动重试，要看它是否卡在同一时刻"
category: 算例运行
severity: 警告（误读为崩溃而放弃一次正常的运行，或反过来忽视真正的死点）
first_seen: 2026-12-21
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - CRASH BY
  - negative volume
  - 重试
  - 引擎
  - 网格畸变
  - output
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L145-L204
  - MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L113-L141
---

# 3D 日志里的 CRASH BY 不是致命错误

## 错误信息 / 现象

`output` 中出现：
```
   ascii_output() --------------------------------
      CRASH BY
      rem              = 4 cells with negative volume
      rem              = i,x,y,z,r = 1 -1.00116e-05 0.00187504 0.00304718 0.00357788
      rem              = i,masses  = 1 3.69079e-13 0 0 0 0
      ...
   compute() -------------------------------------
      time             = 8.2431e-09          <- 时间倒退：回到段首
      dt               = 4.5541e-11           <- 步长缩小为原来的 sqrt(0.5)
      segflag          = 1
```
容易有两种误读：以为程序崩了；或者反过来，对反复出现的 CRASH 不加理会。

## 原因

- 这是 `compute()` 的检查函数在报告“本步失败”：网格被压扁出现负体积（内爆后期、激波与界面相互作用时常见）；
- 引擎收到失败码后**丢弃本段**，回到段首状态，把步长乘以 `sqrt(0.5)` 重算——日志上看就是时间倒退；
- 同一段首状态累计失败 4 次才判定它“有病”并回退到更早的状态。
- 根因分类：源码行为（设计如此）。

**源码机制**：
```
compute.r:L169-L171   vol = CK_vol(cn, r);  neg = min(vol) <= 0;  ...   -> code = 2
MULTI2025.r:L130-L139 if (res.code == 2) { if(state.ntry >= ntrymax){ remove_state; state = get_state; } state.ntry+1; update_state }
```

## 修复

- **零星出现、时间在推进**：不用管（`M3D_spherical_1G_25k` 整个运行有 20 多处 CRASH BY，最后正常结束）；
- **反复出现在同一时刻**（步号倒退超过 10 步、同一时间点出现成片的 CRASH）：才是死点——
  加密网格（提高 `na`/`nb`）、增大流体子循环数 `hcycles`、把 ALE 窗口的 `aleoff` 推后或提前做一次重映；
- 真正的异常退出看这两个标志：日志没有 `rem = terminated`；`Allocated memory: N-M=K` 的 K 不为零。

## 锚点

- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/compute.r:L145-L204` — hydrocheck（负体积/NaN 及清单打印）
- `MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L113-L141` — 失败处理主循环
- `MULTI-3D.2026.2/r94/25_dt_engine/MULTI2025.r:L217-L270` — 段积分（失败即丢弃本段）
- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/User.r:L46` — ntrymax = 4

## 预防

- 判读 3D 运行健康度看三样：`tail -3 output.csv` 的步号/时间是否推进、`CRASH BY` 是否聚集、结束标志是否齐全。
- 高分辨率内爆算例后期出现 CRASH 是常态，不要看到就停。

## 延伸

- 对应 skill：`.claude/skills/multi-3d-case-runner/knowledge/troubleshooting.md`、`multi-3d-architecture/knowledge/dt_engine.md`
- 中文手册：MULTI-3D_manual_zh.pdf §5.8、§9.4、§11.6

---

## 维护日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建 | claude |
