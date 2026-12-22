# 陷阱：matplotlib 逐帧出动画——每帧 `bbox_inches="tight"` 画布大小不同、窗口罩不住轨迹、片头静止帧

**日期**：2026-12-03  **场景**：247R 卸载波头标记动画（`work/weituo_247R/redo2d/head_sound/hs_anim.py`）：每个快照画一张
固定欧拉窗口的"密度 | v_r"双面板图并叠加波头标记，拼成 GIF / MP4。首次合成时 PIL 报 `ValueError: images do not match`
（`diff_frame.paste(fill, mask=…)`），第一反应以为是 Pillow 10.2.0 的 GIF 写出 bug——其实是自己存的帧尺寸不一致。

## 症状 → 根因 → 改法

1. **PIL `images do not match`、ffmpeg 在某帧断掉** → 帧尺寸不一致。
   逐帧 `savefig(bbox_inches="tight")` 时画布 = 当前帧所有艺术对象的紧致框；标题文字每帧都在变（数字位数、条目数），
   宽度就跟着变（56 帧出了 6 种宽度，954–1049 px）。**先量帧尺寸再怀疑库**：
   `{Image.open(p).size for p in frames}` 必须只有一个元素。
   改法（`hs_anim.content_bbox`）：把所有帧先画一遍，每帧取"各 axes 的紧致框（含标题、轴标、刻度、色标条）+ suptitle + figure 级图例"
   的并集（**不要用 `fig.get_tightbbox()` 的默认结果去推**——自己按艺术对象取并集，figure patch 不算在内），再对所有帧用同一个
   `savefig(..., bbox_inches=<固定 Bbox（英寸）>)`。面板位置帧间不动，GIF 的差分帧也小。suptitle / figure 级图例按 figure 分数定位，
   裁剪后以新画布为基准居中——固定画布下所有帧一致，无妨。
2. **末帧的标记被窗口边切掉** → 窗口按"典型时刻"定，没核对轨迹终点。τ=10.85 ns 时波头已到 179 µm 深（r=121），
   r 下沿取 130 就把红圈切了、蓝点出了画。**定窗口前先读轨迹表的首末值**（`frame_index.csv` / `head_trajectory.csv`），留 ≥20 µm 余量；
   不要凭记忆估末端深度（当时心算 144，实际 173–179）。
3. **片头十几帧一片静止** → `tags()` 列出全部快照（t=0.25–14.0 ns），而窗口（x≥480）要等激波进了样品才有内容。
   从"事件前 <1 ns"起播（`TAU_MIN=-0.9`），静止帧只留 3–4 帧做引子。`load_fields` 的帧范围与 `tags()` 不一定相同，别混用。
4. **脊线隐藏后刻度小线还在** → 样式带了 top/right ticks。`tick_params(top=False, right=False)`；自由边缘（r=300）正好在图顶边，
   顶刻度会捣乱。
5. **裁掉起点后缓存字典 KeyError** → 轨迹线遍历"到当前帧为止的所有帧"，但被裁掉的帧从未加载。用 `cache.get(j)`。

## judge 不可用时的质量自检

- 帧数 / 尺寸：PNG 帧尺寸集合 = 1 个元素；`ffprobe -count_frames` 的 `nb_read_frames` = 帧数；MP4 用
  `pad=ceil(iw/2)*2:ceil(ih/2)*2:color=white` 补成偶数（yuv420p 要求），多出的一行在**底部**（比对时要 `m[:-1]`，
  错位一行会让平均色差从 1.1 涨到 5.5）。
- GIF 调色：逐帧 `convert("RGB")` 后与源 PNG 比 max|ΔRGB|——本场平均 0.31/255、>24 的像素 0.2%；再抽 1–2 帧肉眼看青线、灰底有没有变色。
- MP4：libx264 crf 17 对原始帧平均 1.1/255。
- 文字重叠：脚本内置 `text_overlaps(fig)`（标题、轴标、刻度、图例条目两两 bbox，**含 `fig.legends`**——`prl_common.audit` 不查它），
  每帧跑一遍，有碰撞就停。
- 人工看四个位置最容易出问题的帧：首帧、事件刚发生的那一帧（几个标记常挤成一簇）、两三个中间帧、末帧。

## 配套

- `matplotlib-data-driven-labels-audit.md`（标注 / 图例审计的细节）；原则同 `judge-content-claims-verify-by-pixels.md`：
  数值审计过了不等于图对了，最后还是要看图。
