# 陷阱：matplotlib 图内标注的"按数据放置 + 数值审计"——七个会让审计失真的细节

**日期**：2026-12-02  **场景**：247R 欧拉坐标图（euler_maps / euler_rt）的区域标注要"放在对的区域、不压线、不出轴"，
且交付前只做数值审计（不过人眼预筛，直接交 judge）。做法：先 `text()` 画出来 → `canvas.draw()` → 取 bbox 换算回数据坐标
→ 检查（在轴内、该框内 ≥90% 单元属于目标区域、不碰任何叠加线、不碰已放的标注）→ 不合格就 `remove()` 换下一个候选位。

## 会让审计失真的细节（都实际踩过）

1. **`Annotation.get_window_extent()` 把箭头也算进去**（matplotlib ≥3.11：`Bbox.union([text_bbox, arrow_patch])`）。
   带 leader 线的标注要用 `Text.get_window_extent(t, renderer)` 只取文字框；否则文字框被箭头撑大，审计报假的"压线"。
2. **`set_ylim(min, max)` 会把 `invert_yaxis()` 翻回去**：先设限再反转，或直接 `set_ylim(max, min)`。
   （x–t 图"时间向下"的标题与坐标轴方向相反就是这么来的，且过了两轮才被 judge 抓到。）
3. **画布 dpi ≠ 存图 dpi**：constrained-layout 的 figure 在 draw 时是 100 dpi，`savefig(dpi=150)` 才放大。
   审计比较"图例是否出画布"要除以 `fig.dpi` 换成英寸，不要比像素。
4. **只有两个顶点的线能穿过标注而审计看不到**：`axhline/axvline/plot([x0,x1],[y,y])` 的采样点只有端点。
   审计前把线按 ≤2 px 重采样（`line_samples`）。
5. **图例句柄不渲染 path effects 的"芯"**：带描边的线在图例里只剩光晕。句柄用纯色线；白芯线用
   `Line2D(color="white", marker="o", markerfacecolor="white", markeredgecolor="black")`；图例底色改白（灰底上浅灰块分不清）。
6. **图例宽度要量，不要估**：标签改长两句话就从 6.4 in 涨到 9.2 in，直接出画布。定稿前用 `fig.canvas.draw()` 后读
   `legend.get_window_extent().width / fig.dpi`；3 列按列优先填充，最长的几条要分到不同列。
7. **目标掩码本身要可信**：用质量分数（f>0.5）判"金刚石"会把稀薄蒸气算进去；用 `ρ·f ≥ 1 g/cc`。
   判"未激波"用 P<0.01 Mbar、"已激波"用 P>0.1 Mbar（近缘带被侧向卸载，压强低，阈值不能高）。

8. **`prl_common.audit` 只查坐标轴级图例（`ax.get_legend()`），不查 `fig.legend`**：用 figure 级图例时它照样报 CLEAN，
   而图例压着 x 轴标签/刻度标签的碰撞只有 judge 才看得见（2026-12-03 波头轨迹图）。多面板图每面板一个 `ax.legend(H, L, loc="upper center",
   bbox_to_anchor=(0.5, -0.30))`，让审计覆盖到；字号比例要协调（小面板图：轴标 9.5、刻度 8、图例 6.8，而不是配方默认的 15/12/10.5）。

## 配套经验

- 候选位按"组"给：每组第一个合格者即止，否则同组的后续候选会报"与已放的自己重叠"。
- 标注要在**最终布局之后**放：色标条、图例、总标题都会让 constrained layout 重新分配面板尺寸，文字的"数据坐标宽度"随之改变。
- `EULER_DEBUG=1` 打印每个被丢弃标注的原因（出轴/区域占比/压线/压字），比看图快。
- 这套数值审计 CLEAN 之后 judge 仍会打回**内容**问题（线定义、色标下限、前沿钩形），所以审计只解决版式，内容要另查。
- 图上的**数字**同样要"按数据放置"：标题/角标里的计数、比例、日期必须是算出来的。`multi-3d-postproc/tools/make_figs.py`
  曾把 1G_25k 的单元数 24178 写死在标题里，用到 MG_130k（103263 个单元）上就交付了一张标题数字错的图（2026-12-22，目检才发现）。
