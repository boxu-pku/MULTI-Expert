---
title: "读 r94A 二进制（B<时间>/RESTART/solid3d）读出乱码：项头是两个 8 字节 long，B 文件里的数组是 float32"
category: 文件格式
severity: 警告（不报错但数值全错）
first_seen: 2026-12-21
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - r94A
  - 二进制
  - B文件
  - RESTART
  - float32
  - 数据格式
source_anchors:
  - MULTI-3D.2026.2/r94/lib-4.3/IO.r:L616-L660
  - MULTI-3D.2026.2/r94/kernel-4.4/D.h:L3-L11
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L53-L56
---

# 读 r94A 二进制读出乱码

## 错误信息 / 现象

用自己的脚本按“4 字节类型 + 4 字节长度 + double 数组”去读 `B1e-09`、`RESTART12`、`solid3dA`：
读出来的数是 1e-300 量级或巨大的负数，或者读到一半就错位。

## 原因

r94 的 `sgraba` 写出的格式是：

```
"r94A"                                  4 字节魔数
每一项:  int64 类型码  int64 计数   数据
```

- 类型码与计数用的是 C 的 `long`，在 x86_64 Linux 上是 **8 字节**，不是 4；
- 类型码：2 字符串、−1 成员名、3 int32、4 float32（r94 的 real）、5 float64（double）、≥1000 列表；
- 结构 = 列表，首元素是成员名目录（名字带尖括号，如 `<r>`）；
- **`B<时间>` 里的数组被转成了 float32**（类型码 4）：输出前做了线性插值与 `real()` 转换；
  而 `RESTART`、`solid3dA/B` 里多数是 double（类型码 5）。按 double 读 float32 自然是乱码。
- 根因分类：文档缺失（格式只写在源码里）。

**源码机制**：
```
IO.r:L640-L643   fwrite(&tipo,sizeof(long),1,fp);  fwrite(&numero,sizeof(long),1,fp);  fwrite((char*)(d->p.d),sizeof(double),...)
binary_output.r:L55   out#j = real(f1 * (s1#j) + f2 * (s2#j));
```

## 修复

- 不要手写解析，用现成读取器：`.claude/skills/multi-3d-postproc/tools/r94io.py`
  （`load(path)` 读任意 r94A 文件，`as_dict()` 把结构转成字典）；
- 自己写时按上面的类型码分派，头用 `<qq`（两个 int64），float32 用 `<f4`。

## 锚点

- `MULTI-3D.2026.2/r94/lib-4.3/IO.r:L616-L660` — SGrabaItem：各项的写法
- `MULTI-3D.2026.2/r94/lib-4.3/IO.r:L679-L680` — 魔数 r94A 与递归入口
- `MULTI-3D.2026.2/r94/kernel-4.4/D.h:L3-L11` — 类型码定义
- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L53-L56` — 插值与 real() 转换

## 预防

- 读二进制前先 `od -A d -t x1 -N 64 <文件>` 看头：`72 39 34 41` = r94A。
- 对读出的量做合理性检查（节点数 = `#r/3`、温度量级 eV、密度量级 g/cm³）。

## 延伸

- 对应 skill：`.claude/skills/multi-3d-postproc/knowledge/data_formats.md`
- 中文手册：MULTI-3D_manual_zh.pdf §3.7

---

## 维护日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建 | claude |
