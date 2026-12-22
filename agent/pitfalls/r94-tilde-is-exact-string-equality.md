---
title: "r94 的 `~` 是字符串精确相等（LexEq），不是子串/前缀匹配：误读 binary_output.r 的变量名过滤"
category: 源码阅读
severity: 警告（能跑，但误读源码会得出错误结论、给出错误建议）
first_seen: 2026-12-22
last_verified: 2026-12-22
verifier: claude
status: stable
tags:
  - r94
  - 运算符
  - 字符串
  - LexEq
  - binary_output
  - 源码阅读
source_anchors:
  - MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L86-L95
  - MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/binary_output.c:L109-L115
---

# r94 的 `~` 是字符串精确相等，不是子串匹配

## 错误信息 / 现象

### 形式 1：把过滤条件读宽了
读 `binary_output.r` 写目录文件的那段：

```r94
# MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L91-L93
                if(name ~ "rho")    m2d_write(name, 0:0);
                else if(name ~ "r") nada;
                else                m2d_write(name, 0);
```

把 `~` 当成子串/前缀匹配，于是得出“变量名里带字母 r 的（如 `press`、`Tr`）都会被跳过”
的错误结论，并据此建议“新变量名不能含 r”。事实是 `<时间>.d` 里 `Tr` 正常出现。

### 形式 2：把相等读成前缀
`material.r` 里的 `if(name ~ "HDC")` 被解释成“以 HDC 开头即可”，实际只有名字**恰好**是 `HDC` 才匹配。

## 原因

- r94 的中缀 `~` 是 **lexeq（字符串相等）**，等价于“字符串版的 `==`”；
- 翻译成 C 后是 `LexEq(...)`（可在算例目录编译出的 `.c` 文件里直接看到）；
- 根因分类：用户操作错（凭其它语言的习惯猜运算符语义）。

**源码机制**（编译产物）：
```
binary_output.c:L111   if(DRun&&DTest(LexEq(V(13),C(11))))     $-- C(11) = "rho"
binary_output.c:L114   if(DRun&&DTest(LexEq(V(13),C(12))))     $-- C(12) = "r"
```

## 修复

- 读 r94 源码时把 `a ~ b` 读作 `a == b`（字符串相等）；需要“包含/前缀”语义的要用 `regex` 等函数；
- 不确定某个运算符的语义时，看翻译结果：算例目录下每个 `X.r` 都有对应的 `X.c`
  （`x.2.library` 翻译生成），`grep -n 'LexEq\|DTest' X.c` 即可；
- 给输出变量取名不必避开字母 r；真正要避开的是与现有变量**同名**（`r`、`rho`、`T` …）。

## 锚点

- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/binary_output.r:L86-L95` — 写目录时的名字判断
- `MULTI-3D.2026.2/cases/M3D_spherical_1G_25k/binary_output.c:L109-L115` — 翻译后的 LexEq 调用
- `MULTI-3D.2026.2/cases/M3D_spherical_MG_25k/material.r:L40` — `if(name ~ "HDC")`（相等而非前缀）
- 2009_r94_manual.pdf §5 — 运算符表（`~` = lexeq）

## 预防

- 运算符语义以 r94 手册和翻译产物为准，不靠类推。
- 写知识条目时凡是“因为某行代码所以会怎样”的推断，先看一眼对应 `.c`。

## 延伸

- 对应 skill：`.claude/skills/multi-3d-postproc/knowledge/pitfalls.md`、`multi-architecture/knowledge/compile_chain.md`
- 中文手册：MULTI-3D_manual_zh.pdf §3.4、附录 B

---

## 维护日志

| 日期 | 改动 | 改动人 |
|---|---|---|
| 2026-12-22 | 初始创建（撰写 MULTI-Expert v1.1 时先写错、经编译产物核实后改正） | claude |
