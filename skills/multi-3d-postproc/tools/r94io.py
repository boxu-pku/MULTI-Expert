#!/usr/bin/env python3
"""r94io.py -- 读取 MULTI (r94) 的 r94A 二进制文件（B<time>、RESTART<n>、static_cn* 等）。

格式（见 r94/lib-4.3/IO.r 的 sgraba/scarga）：
    "r94A" + 递归项；每项 = int64 类型码 + int64 计数 + 数据
    类型码  2: char(字节串)   -1: 关键字名(字节串, 用于结构的成员名)
            3: int32        4: float32      5: float64
            >=1000: 列表, 计数 = 元素个数, 随后是各元素
    结构(struct) = 列表, 其第 0 个元素是“成员名目录”(字符串列表), 其后依次是各成员。
"""
import struct
import numpy as np

def _read_item(f):
    t, n = struct.unpack('<qq', f.read(16))
    if t in (2, -1):
        return f.read(n).split(b'\0')[0].decode('latin1')
    if t == 3:
        return np.frombuffer(f.read(4 * n), dtype='<i4').copy()
    if t == 4:
        return np.frombuffer(f.read(4 * n), dtype='<f4').copy()
    if t == 5:
        return np.frombuffer(f.read(8 * n), dtype='<f8').copy()
    if t >= 1000:
        return [_read_item(f) for _ in range(n)]
    return None                      # 空值 * / 函数指针

def load(path):
    """读入 r94A 文件；结构返回 dict，普通列表返回 list，向量返回 numpy 数组。"""
    with open(path, 'rb') as f:
        magic = f.read(4)
        if magic != b'r94A':
            raise ValueError(f'{path}: 不是 r94A 文件 (magic={magic!r})')
        return _read_item(f)

def as_dict(obj):
    """把 r94 结构（首元素为成员名目录的列表）转成 dict。"""
    if isinstance(obj, list) and obj and isinstance(obj[0], list):
        keys = [k.strip('<>') for k in obj[0]]      # 成员名形如 "<r>"
        return dict(zip(keys, obj[1:]))
    return obj

def load_case_dump(casedir, time):
    """读取 B<time> 并把 cn 成员指向的 static_cn 文件展开成数组。返回 (data, cn)。"""
    import os
    d = as_dict(load(os.path.join(casedir, f'B{time:g}')))
    cn = d['cn']
    if isinstance(cn, str):
        cn = load(os.path.join(casedir, cn))
    return d, cn
