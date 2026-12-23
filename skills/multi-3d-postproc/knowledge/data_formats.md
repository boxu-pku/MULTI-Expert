---
title: r94A 二进制格式与全部数据文件的字节布局
skill: multi-3d-postproc
category: reference
source_anchors:
  - MULTI-3D.2026.2/r94/lib-4.3/IO.r:L612-L682
  - MULTI-3D.2026.2/r94/lib-4.3/IO.r:L698-L710
  - MULTI-3D.2026.2/r94/kernel-4.4/D.h:L3-L11
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L113-L145
  - MULTI-3D.2026.2/r94/multi_data-2.3/m2d_format.r:L3-L25
  - MULTI-3D_manual_zh.pdf §3.5
doc_ref: "MULTI-3D_manual_zh.pdf §3.5（r94 二进制文件格式）、§12.1"
created: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - r94A
  - sgraba
  - scarga
  - 二进制格式
  - B文件
  - RESTART
  - solid3d
---

# r94A 二进制格式与全部数据文件

> **TL;DR**：B\<时间\>、RESTART\<n\>、static_cn*、solid3d* 都是 sgraba 写出的 r94A 格式：
> 4 字节魔数 `r94A`，然后递归地"int64 类型码 + int64 计数 + 数据"；结构 = 列表且首元素是
> 尖括号成员名目录。x86_64 上头是 2×8 字节，B 文件数组是 float32。

## 1. 原理 / 设计动机

r94 解释器内部所有数据（向量/字符串/列表/结构）共用一个 D 结构，sgraba 把它按类型码
顺序化，scarga 反序列化。掌握该格式即可脱离任何 MULTI 工具、用任意语言读取结果——本
skill 的 Python 读取器 r94io.py 全部实现只用了 30 行。

## 2. 源码实际实现 / 权威定义

### 2.1 关键位置

| 功能 | 锚点 | 说明 |
|---|---|---|
| sgraba 写文件（含魔数） | `MULTI-3D.2026.2/r94/lib-4.3/IO.r:L612-L682` | `_sgraba2` 在 L679 写 "r94A" 后递归 SGrabaItem |
| 每项头部 sizeof(long) | `MULTI-3D.2026.2/r94/lib-4.3/IO.r:L621-L622` | `fwrite(&tipo,sizeof(long),1,fp)` → x86_64 为 8 字节 |
| scarga 读文件 | `MULTI-3D.2026.2/r94/lib-4.3/IO.r:L698-L710` | 先读 tipo/numero，≥1000 递归成列表 |
| 类型码定义 | `MULTI-3D.2026.2/r94/kernel-4.4/D.h:L3-L11` | CHAR=2, INT=3, REAL=4, DOUBLE=5, LISTA=1000 |
| real=float32 | `MULTI-3D.2026.2/r94/kernel-4.4/D.h:L1` | `typedef float real;` |
| B 文件成员打包 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L113-L145` | select_output 决定成员与节点/单元属性 |
| 插值时转 float32 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L55` | `out#j = real(...)` |
| cn 拆到 static_cn1/2 | `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L62-L73` | gridid==1→static_cn1，==2→static_cn2 |
| MF01/MF02 空壳 | `MULTI-3D.2026.2/r94/multi_data-2.3/m2d_write.r:L17-L33` | m2d_open 写两个文件与魔数 |
| MF 格式说明 | `MULTI-3D.2026.2/r94/multi_data-2.3/m2d_format.r:L3-L25` | 目录 38 字节/条目布局 |

### 2.2 核心代码/格式片段

```
/* MULTI-3D.2026.2/r94/lib-4.3/IO.r:L616-L622 —— 每个项的头部 */
static void SGrabaItem(fp,d) FILE *fp; D *d;
{
   long tipo,numero;
   tipo=d->t; numero=d->n;
   if(d->t==D_TIPO_CHAR){
      fwrite(&tipo,sizeof(long),1,fp);   /* 8 字节类型码（x86_64） */
      fwrite(&numero,sizeof(long),1,fp); /* 8 字节计数 */
      fwrite(d->p.c,1,d->n,fp);
   }
```

## 3. 要点速查

字节布局规则（源码 + 手册 §3.5 双重核对）：

1. 文件头 4 字节魔数 `r94A`（`MULTI-3D.2026.2/r94/lib-4.3/IO.r:L679`）。
2. 之后是递归"项"：**int64 类型码 + int64 计数**，再跟数据。x86_64 的 `long` 是
   8 字节——不要按 4 字节头解析。
3. 类型码：2=字节串（`\0` 结尾预留）、−1=结构成员名（写字符串前先写 aux 关键字，
   见 `MULTI-3D.2026.2/r94/lib-4.3/IO.r:L626-L631`）、3=int32、4=float32、5=float64、≥1000=列表（计数=元素个数）；
   空值/函数指针只写 16 字节头，无数据。
4. **结构 = 类型码 ≥1000 的列表，且第 0 个元素是成员名目录**（形如 `<r>` `<T>` 的
   字符串列表），其后依次是各成员。读时把目录剥掉尖括号即得成员名。

B\<时间\> 的成员（`MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L113-L145`；长度以 1G_25k 实测）：

| 成员 | 属性 | 长度（B0 实测） | 含义 |
|---|---|---|---|
| r | 节点 | 3×节点数（16902 → 5634 节点），float32，cm | 节点坐标 x,y,z |
| T、Tr | 节点 | 节点数（5634），float32，eV | 电子/辐射温度 |
| depo | 单元 | 单元数（24178），float32 | 激光沉积功率密度 state.depo/vol |
| rho | 单元 | 单元数（24178），float32，g/cm³ | 总密度 mc/vol |
| zeff、int | 单元 | 单元数（24178），float32 | 有效电离度、激光强度 |
| f1..f8 | 单元 | 单元数，float32 | 各材料分密度；本算例 5 种材料 → f1..f5 |
| cn | — | 字符串 "static_cn1" 或 "static_cn2" | 连接关系所在文件名 |

static_cn*：int32 数组，4×单元数个节点编号（从 1 起），每 4 个是一个四面体。
注意 B 文件里数组是 float32：MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L55 的 `real()` 转换 + D.h 的
`typedef float real`。RESTART 里的 r/v/te/tr/ei 等同为 float32。

MF01/MF02（`<时间>.d`/`<时间>`，2D 兼容空壳）：`.d` 头 5 字节 "MF01\n"，之后每变量
38 字节：16 字节名字 + 8 字节起始位置（ASCII，从 1 起）+ 8 字节长度 + "\n"
（`MULTI-3D.2026.2/r94/multi_data-2.3/m2d_format.r:L3-L25`）；`<时间>` 头 4 字节 "MF02"，其后是 float32 原始数据——
3D 里 binary_output.r 写的是占位零（实测文件恰 52 字节 = 4 + 12×4）。

## 4. 典型用法：一个真实读取例子

用 `$MULTI_ROOT/.claude/skills/multi-3d-postproc/tools/r94io.py`
读取 `MULTI-3D.2026.2/cases/M3D_spherical_1G_25k`（2026-12-21 完整运行，2026-12-22 实测）：

| 文件 | 实测 |
|---|---|
| B0 | 5634 节点 / 24178 单元（网格 A，cn=static_cn1）；T、Tr、depo 全 0；rho 3e-4–19.05 g/cm³ |
| B6e-09 | 5953 节点 / 25747 单元（网格 B，cn=static_cn2）；T ≤ 4136.97 eV，Tr ≤ 341.48 eV，rho 3.99e-5–48.9996，depo ≤ 1.18e24 |
| B1e-08 | 同网格 B；T ≤ 3644.45 eV，Tr ≤ 305.47 eV，rho 1.73e-5–72.5592，depo 全 0（激光已结束） |
| RESTART46 | 成员 gclass,step,time,dt,ntry,cn,r,v,planes,mat,mass,te,tr,ge,ei,depo,int,gridid；实测 step=460、time=9.9399e-09 s、gridid=2、gclass=`<octa>`、mass 5×25747 |
| solid3dA | 成员 type,cn,r,node,cell,ictrl,rsurf,sangle,layersF,layersA,pointsF,pointsA,surf3d,ncore,extmin,zonpar,zonarea；cell.id 区域单元数 812/3264/10560/3422/6120（id1–5），ncore=8，extmin=0.15 cm，sangle=0.26179939（=π/12，即 1/48×4π） |
| solid3dB | cell.id 区域单元数 812/3264/8448/8264/4959 |

读取代码（完整 API 见 `python_recipes.md`）：
```python
# 摘自 .claude/skills/multi-3d-postproc/tools/r94io.py:L28-L41
def load(path):
    with open(path, 'rb') as f:
        magic = f.read(4)
        if magic != b'r94A':
            raise ValueError(f'{path}: 不是 r94A 文件 (magic={magic!r})')
        return _read_item(f)

def as_dict(obj):
    if isinstance(obj, list) and obj and isinstance(obj[0], list):
        keys = [k.strip('<>') for k in obj[0]]      # 成员名形如 "<r>"
        return dict(zip(keys, obj[1:]))
    return obj
```

## 5. 与其他部分的耦合

| 方向 | 关联部分 | 关系 |
|---|---|---|
| 写入方 | binary_output.r / MULTI2025.r | B、static_cn、RESTART 都走 sgraba |
| 读取方 | mpp26_data.r 的 mpp26_load_m3d | scarga 读 B 并按长度区分节点/单元量 |
| 读取方 | r94io.py | 本 skill 的 Python 读取器 |
| 格式同源 | MULTI-2D 的 RESTART/fort 族 | 同一 IO.r，2D skill 亦可参考 |

## 6. 常见错误

| 错误信息 | 原因 | 修复 |
|---|---|---|
| `struct.error: unpack requires a buffer of 16` / 乱码 | 按 4 字节解析头部 | 头部是 2×int64，用 `<qq` |
| 数值数量对不上节点/单元数 | 把节点量当单元量（或反之） | 按长度判别：len(r)/3=节点数，len(rho)=单元数 |
| `scarga : bad file format` | 文件被 Clear/文本编辑破坏 | 重跑或续算恢复；不要手改二进制 |
| 读 B 文件 T 形状不是 (N,3) 却 reshape 失败 | r 是一维平铺的 x,y,z | reshape(-1,3) |

## 7. 已知陷阱 / 与文档的差异

- MF01 目录条目数与 B 成员数不同：`<时间>.d` 是占位空壳目录，不含真实数据（见
  `pitfalls.md`）。
- static_cn 编号从 1 起，转 0-based 索引要减 1（make_figs.py 的做法）。
- agent/pitfalls/m3d-r94a-float32-int64-headers.md（8 字节头 + float32 数组）。

## 8. 延伸阅读

- 相关条目：`overview.md`（文件一览）、`python_recipes.md`（读取示例）
- 手册：MULTI-3D_manual_zh.pdf §3.5（r94A 格式与 B 成员表）、§12.4（Python 读取）

## 9. 变更日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（IO.r/D.h 源码核对 + 1G_25k 产物实测） | claude |
