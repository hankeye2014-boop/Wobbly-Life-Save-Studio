#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""晃晃人生 · 单机存档管理器 v2 (Wobbly Life Save Studio)"""
import base64
import glob
import json
import os
import shutil
import struct
import sys
import webbrowser
import zlib
from collections import Counter
from datetime import datetime

from PyQt5.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QFormLayout, QFrame,
    QHBoxLayout, QLabel, QListWidget, QMessageBox, QPushButton,
    QSpinBox, QDoubleSpinBox, QTabWidget, QVBoxLayout, QWidget, QCheckBox,
    QStatusBar
)

SAVE_ROOT = os.path.join(os.environ["USERPROFILE"], "AppData", "LocalLow",
                         "RubberBandGames", "Wobbly Life", "Save")
APP_DIR = (os.path.dirname(os.path.abspath(sys.executable))
           if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__)))
BACKUP_DIR = os.path.join(APP_DIR, "backups")
UNLOCK_SAVE_URL = "https://www.nexusmods.com/wobblylife/mods/133?tab=files"
UNLOCK_DATA_B64 = (
    "eNo9nVsSJbmNZPeS3wozvh/aikwffPYC2kw/qt57Hyd5a2asRlUZeSOCBBzuIID475/x55//+tPqNNuV/OWU9xd8X19PxX4uBbN6"
    "qW2H8Jf/848/y5feco1fKTF+Ydj0lTbGF8p0tacRvO1/WS40ftWZnP2mSfxi8/lrsZVvN29C6yvnvP8K+sXZsx9mfqZt/wWT01dN"
    "9p/JO2aX4xqp/eW4sDaz7TTxS6NwYeOaUlP6li0r5cTdczy3ziP1Wu36XOnuC3a7r3rjv+gs/92tMWY5F7pSzS6pf2XqZdo0XwvG"
    "fvynNaefIbX9fnEU03vUDXnXuNvH75tvl2Jm2d2ubM6Fy/Mvee9vFl+/4Or8+mqLFZ0jhDFDDPPeuo5hnOddF/8I3Izf5v51zB6N"
    "rzmaei+MZvie3TcCDxrq4GlD5LWKK/yfEHjtc+FoqzTb9mf75hez71+bI+sfwURfarT3F3dPMdRuvxQb6xhL+Xpu9ttse2/d5zLa"
    "uXBGF3tx4avJtS+kVHkZ1rGmELJxcfqczoW+tzlnXl+eeuu5Lb9o5+ebDbM0HrHcncHG+m6sh0sOowizfnW38DUsZ8W5mvN3Hb3z"
    "tWy3PlO4a/BjsUdYT3OmuIlJRHtvbVc3qTuMorPqgd38ig+Ff3XZWB+NC+Ouoxu1+Jy/tLdh9XrTXeO39lwOU7O5rXNh5UUn1vvF"
    "EHRhHtx1sKIppuByc2ndZ2ysrPO8wg4uyXrC17vpH/bNVdsZ0/y5sOTlbTXhM6wDPhML1jPkYbHEmrIv++5M9/ylyZ/kPgsvwy/W"
    "zf/ae5S462zW3l+UIbPg2MMOmQUv+6vNms/G2FJ2jp+8bz3mLsaMxjoOlqeE+hXD/xpptl5XGnje3RlWqtXUPvySW/s2eBlcyHbr"
    "8K7i11vwYp2JyeoarWNiCesGKYoJM82KO1R3Lox5zTHwfRe8rvaGLXRYT++uYcttmGu4K3i3q/XfnpF1jIG9rnF9c3hTgg3BvQUf"
    "a7lQFwu+uDpYbK3xz8+EWgzrMb27fp0WmOBm+3yvsvCWvz5G+JLzfsfSZyzhruMq2/LiGAXbHFKesvX0Ob8wiOKnc8/Ca2NP4wa+"
    "5FwFAOpm6K1zLdHGYMsPKXzyo3ttysQLS/u6n9w/mbGcacZUey/0XjtYv7TY8IAxfb2t8c3dJmA73U73ZXowaXYuBAD4xWr3V/Zw"
    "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"
)

# ---------- MS-NRBF (.NET BinaryFormatter) 解析 ----------
PRIMITIVE_FMT = {
    1: ("?", 1), 2: ("B", 1), 3: ("char", 2), 5: ("16s", 16),
    6: ("d", 8), 7: ("h", 2), 8: ("i", 4), 9: ("q", 8),
    10: ("b", 1), 11: ("f", 4), 12: ("q", 8), 13: ("q", 8),
    14: ("H", 2), 15: ("I", 4), 16: ("Q", 8), 18: ("str", -1),
}
BT_PRIMITIVE, BT_OBJECT, BT_SYSTEM_CLASS = 0, 2, 3
BT_CLASS, BT_PRIMITIVE_ARRAY = 4, 7


class Reader:
    def __init__(self, data):
        self.d, self.p = data, 0

    def u8(self):
        v = self.d[self.p]; self.p += 1; return v

    def u32(self):
        v = struct.unpack_from("<I", self.d, self.p)[0]; self.p += 4; return v

    def i32(self):
        v = struct.unpack_from("<i", self.d, self.p)[0]; self.p += 4; return v

    def lps(self):
        length = shift = 0
        while True:
            b = self.u8()
            length |= (b & 0x7F) << shift
            if not (b & 0x80):
                break
            shift += 7
        s = self.d[self.p:self.p + length].decode("utf-8", errors="replace")
        self.p += length
        return s

    def primitive(self, ptype):
        start = self.p
        if ptype == 18:
            return self.lps(), start
        fmt, size = PRIMITIVE_FMT.get(ptype, (None, 0))
        if fmt is None:
            return None, start
        if fmt == "?":
            val = bool(self.u8())
        elif fmt == "char":
            val = self.d[self.p:self.p + 2].decode("utf-16-le", errors="replace")
            self.p += 2
        else:
            val = struct.unpack_from("<" + fmt, self.d, self.p)[0]
            self.p += size
        return val, start

    def skip_primitive(self, ptype):
        if ptype == 18:
            self.lps()
        else:
            self.p += PRIMITIVE_FMT.get(ptype, (None, 0))[1]


class Parser:
    def __init__(self, data, collect=False):
        self.r, self.classes, self.hits = Reader(data), {}, []
        self.collect = collect
        self.records = []

    def class_info(self):
        r = self.r
        oid, name, count = r.u32(), r.lps(), r.u32()
        return oid, name, [r.lps() for _ in range(count)]

    def additional_info(self, enum):
        r = self.r
        if enum == BT_CLASS:
            return (r.lps(), r.u32())
        if enum == BT_SYSTEM_CLASS:
            return (r.lps(), None)
        if enum in (BT_PRIMITIVE, BT_PRIMITIVE_ARRAY):
            return r.u8()
        return None

    def member_type_info(self, count):
        enums = [self.r.u8() for _ in range(count)]
        return enums, [self.additional_info(e) for e in enums]

    def read_record(self, depth=0):
        r = self.r
        if r.p >= len(r.d):
            return False
        rec = r.u8()
        if rec == 0x00:
            r.p += 16
        elif rec == 0x0C:
            r.u32(); r.lps()
        elif rec == 0x06:
            r.u32(); r.lps()
        elif rec == 0x0B:
            return False
        elif rec == 0x09:
            r.u32()
        elif rec == 0x0D:
            r.u8()
        elif rec == 0x0A:
            pass
        elif rec == 0x0E:
            r.u32()
        elif rec == 0x08:
            r.skip_primitive(r.u8())
        elif rec in (0x01, 0x02, 0x03, 0x04, 0x05):
            if rec == 0x01:
                oid = r.u32()
                mid = r.u32()
                if mid not in self.classes:
                    raise ValueError(f"Unknown class metadata id {mid}")
                name, members, enums, extra = self.classes[mid]
            else:
                oid, name, members = self.class_info()
                if rec in (0x04, 0x05):
                    enums, extra = self.member_type_info(len(members))
                else:
                    enums, extra = [BT_OBJECT] * len(members), [None] * len(members)
                if rec in (0x03, 0x05):
                    r.u32()
                self.classes[oid] = (name, members, enums, extra)
            fields = {}
            for mname, enum, ext in zip(members, enums, extra):
                if enum == BT_PRIMITIVE:
                    val, off = r.primitive(ext)
                    fields[mname] = (val, off)
                    if mname.lower() == "money" and ext == 8 and isinstance(val, int):
                        self.hits.append((name, mname, val, off))
                else:
                    rec_start = r.p
                    if not self.read_record(depth + 1):
                        return False
                    fields[mname] = ("record", rec_start)
            if self.collect:
                self.records.append((name, oid, fields))
        elif rec == 0x0F:
            r.u32()
            ptype, count = r.u8(), r.u32()
            if ptype == 18:
                for _ in range(count):
                    r.lps()
            else:
                r.p += count * PRIMITIVE_FMT[ptype][1]
        elif rec in (0x10, 0x11):
            r.u32()
            for _ in range(r.u32()):
                if not self.read_record(depth + 1):
                    return False
        elif rec == 0x07:
            r.u32()
            array_type, rank = r.u8(), r.u32()
            lengths = [r.u32() for _ in range(rank)]
            if array_type >= 3:
                for _ in range(rank):
                    r.i32()
            enum = r.u8()
            extra = self.additional_info(enum)
            total = 1
            for L in lengths:
                total *= L
            if enum == BT_PRIMITIVE:
                r.skip_primitive(extra)
                r.p += (total - 1) * PRIMITIVE_FMT[extra][1]
            else:
                for _ in range(total):
                    if not self.read_record(depth + 1):
                        return False
        else:
            raise ValueError(f"Unknown record 0x{rec:02X} at 0x{r.p-1:X}")
        return True

    def run(self):
        while self.read_record():
            pass
        if self.r.p != len(self.r.d):
            raise ValueError("存档未完整解析，可能格式不兼容")
        return self.hits


# ---------- 存档操作 ----------
def find_slots():
    return sorted(glob.glob(os.path.join(SAVE_ROOT, "*", "GameSaves", "SaveSlot_*", "PlayerData_*.sav")))


def settings_path_of(player_data_path):
    return os.path.join(os.path.dirname(player_data_path), "PlayerSettingsData_1.sav")


def locate_fields(path, wanted):
    data = open(path, "rb").read()
    p = Parser(data, collect=True)
    p.run()
    found = {}
    for name, oid, fields in p.records:
        if name in wanted:
            found.setdefault(name, {})
            for k, (val, off) in fields.items():
                if val != "record" and k in wanted[name]:
                    found[name][k] = (val, off)
    return data, found


def save_counts(path):
    p = Parser(open(path, "rb").read(), collect=True)
    p.run()
    c = Counter(n for n, _, _ in p.records)
    return c["ClothingPieceData"], c["VehicleData"]


def patch_fields(path, edits):
    data, found = locate_fields(path, {c: {f for c2, f, _, _ in edits if c2 == c} for c, _, _, _ in edits})
    buf = bytearray(data)
    for cls, field, fmt, value in edits:
        if cls not in found or field not in found[cls]:
            raise ValueError(f"存档中未找到字段 {cls}.{field}")
        _, off = found[cls][field]
        struct.pack_into("<" + fmt, buf, off, value)
    tmp = path + ".wst_tmp"
    with open(tmp, "wb") as f:
        f.write(buf)
    os.replace(tmp, path)
    return True


def merge_unlocked(donor_path, target_path):
    """以全解锁存档为基底，回填用户自己的金钱/统计，写回当前存档槽"""
    donor_data = open(donor_path, "rb").read()
    Parser(donor_data, collect=True).run()
    fields = {"money"}
    _, tf = locate_fields(target_path, {"PlayerMiscData": fields})
    _, df = locate_fields(donor_path, {"PlayerMiscData": fields})
    buf = bytearray(donor_data)
    if "money" in tf.get("PlayerMiscData", {}) and "money" in df.get("PlayerMiscData", {}):
        struct.pack_into("<i", buf, df["PlayerMiscData"]["money"][1], tf["PlayerMiscData"]["money"][0])
    tmp = target_path + ".wst_tmp"
    with open(tmp, "wb") as f:
        f.write(buf)
    os.replace(tmp, target_path)
    return True


# ---------- 全服饰 / 全载具 一键解锁（内置完整清单） ----------
def _lps(d, p):
    n = s = 0
    while True:
        b = d[p]; p += 1
        n |= (b & 0x7F) << s
        if not (b & 0x80):
            break
        s += 7
    return bytes(d[p:p + n]).decode(), p + n


def _gbytes(s):
    p = s.split('-')
    return (struct.pack('<I', int(p[0], 16)) + struct.pack('<H', int(p[1], 16)) +
            struct.pack('<H', int(p[2], 16)) + bytes.fromhex(p[3] + p[4]))


def _gstr(b):
    a = struct.unpack_from('<I', b, 0)[0]
    return (f'{a:08x}-{struct.unpack_from("<H", b, 4)[0]:04x}-'
            f'{struct.unpack_from("<H", b, 6)[0]:04x}-{bytes(b[8:10]).hex()}-{bytes(b[10:16]).hex()}')


def _find_array(data, oid, name):
    pat = b'\x07' + struct.pack('<I', oid)
    start = 0
    while True:
        i = data.find(pat, start)
        if i < 0:
            return None
        try:
            q = i + 5
            if data[q] == 0 and struct.unpack_from('<I', data, q + 1)[0] == 1 and data[q + 9] == 4:
                nm, _ = _lps(data, q + 10)
                if nm == name:
                    return i
        except Exception:
            pass
        start = i + 1


def _parse_clothing_items(data, pos):
    q = pos + 5
    length = struct.unpack_from('<I', data, q + 5)[0]
    _, p2 = _lps(data, q + 10)
    p2 += 4
    cur = p2
    blocks = []
    for _ in range(length):
        if data[cur] != 1 or data[cur + 9] != 1 or data[cur + 9 + 25] != 1:
            raise ValueError('服饰数组格式不符')
        gb = data[cur + 9 + 9:cur + 9 + 25]
        cur += 59
        blocks.append((_gstr(gb), bytes(data[cur - 59:cur])))
    return p2, cur, blocks


_WHITE = struct.pack('<4f', 1.0, 1.0, 1.0, 1.0)
_ID_BASE = 0x6A000000


def _cl_block(base, g):
    return (b'\x01' + struct.pack('<I', base) + struct.pack('<I', 0xFFFFFFFC) +
            b'\x01' + struct.pack('<I', base + 1) + struct.pack('<I', 0xFFFFFFFB) + _gbytes(g) +
            b'\x01' + struct.pack('<I', base + 2) + struct.pack('<I', 0xFFFFFFFA) + _WHITE)


def _veh_block(base, g):
    return (b'\x01' + struct.pack('<I', base) + struct.pack('<I', 0x000000F9) +
            b'\x01' + struct.pack('<I', base + 1) + struct.pack('<I', 0xFFFFFFFB) + _gbytes(g) +
            b'\x01' + struct.pack('<I', base + 2) + struct.pack('<I', 0x00000118) +
            b'\x01' + struct.pack('<I', base + 3) + struct.pack('<I', 0xFFFFFFFA) + _WHITE)


def _parse_vehicle_array(data, pos):
    q = pos + 5
    length = struct.unpack_from('<I', data, q + 5)[0]
    nm, p2 = _lps(data, q + 10)
    if nm != 'VehicleData':
        raise ValueError('载具数组格式不符')
    p2 += 4
    cur = p2
    refs = []
    consumed = 0
    while consumed < length:
        rec = data[cur]
        if rec == 9:
            refs.append(bytes(data[cur:cur + 5])); cur += 5; consumed += 1
        elif rec == 0x0D:
            consumed += data[cur + 1]; cur += 2
        elif rec == 0x0A:
            consumed += 1; cur += 1
        elif rec == 0x0E:
            consumed += struct.unpack_from('<I', data, cur + 1)[0]; cur += 5
        elif rec == 1:
            cur += 9 + 25
            cur += 5 if data[cur] == 9 else 34
            consumed += 1
        else:
            raise ValueError('载具数组含未知元素 0x%02X' % rec)
    return p2, cur, refs


def unlock_all_items(target_path):
    """把内置的全部服饰（671 件）与载具（117 辆）写入存档，返回 (新增服饰, 新增载具)。"""
    raw = json.loads(zlib.decompress(base64.b64decode(UNLOCK_DATA_B64)).decode('utf-8'))
    clothes = [{'guid': s.split('|')[0], 'type': int(s.split('|')[1])} for s in raw['c']]
    vehicles = list(raw['vg']) + list(raw['vs'])

    src = open(target_path, 'rb').read()
    pa = Parser(src, collect=True)
    pa.run()
    recs = {oid: (n, f) for n, oid, f in pa.records}
    wd = next(f for n, oid, f in pa.records if n == 'PlayerWardrobeData')

    def u32(o):
        return struct.unpack_from('<I', src, o)[0]

    edits = []
    seq = [0]

    def new_base():
        seq[0] += 1
        return _ID_BASE + seq[0] * 8

    added_c = 0
    for fname, typ in [('WardrobeHats', 1), ('WardrobeTops', 2),
                       ('WardrobeBottoms', 3), ('WardrobeOutfits', 4)]:
        off = wd[fname][1]
        if src[off] != 9:
            raise ValueError('衣柜引用格式不符')
        _, lf = recs[u32(off + 1)]
        size_off = lf['List`1+_size'][1]
        size = struct.unpack_from('<i', src, size_off)[0]
        aoff = lf['List`1+_items'][1]
        pos = _find_array(src, u32(aoff + 1), 'ClothingPieceData')
        if pos is None:
            raise ValueError('未找到服饰数组')
        p2, end, blocks = _parse_clothing_items(src, pos)
        have = {g for g, _ in blocks[:size]}
        newg = [c['guid'] for c in clothes if c['type'] == typ and c['guid'] not in have]
        nb = [_cl_block(new_base(), g) for g in newg]
        cnt = size + len(newg)
        edits.append((p2, end, b''.join(b for _, b in blocks[:size]) + b''.join(nb)))
        edits.append((pos + 10, pos + 14, struct.pack('<I', cnt)))
        edits.append((size_off, size_off + 4, struct.pack('<i', cnt)))
        added_c += len(newg)

    vl = next((oid, f) for oid, (n, f) in recs.items()
              if n.startswith('System.Collections.Generic.List`1[[VehicleData'))
    v_size_off = vl[1]['_size'][1]
    vpos = _find_array(src, u32(vl[1]['_items'][1] + 1), 'VehicleData')
    if vpos is None:
        raise ValueError('未找到载具数组')
    p2, end, refs = _parse_vehicle_array(src, vpos)
    oid_g = {}
    for n, oid, f in pa.records:
        if n == 'VehicleData':
            goff = f['VehicleID'][1]
            if src[goff] == 1:
                oid_g[oid] = _gstr(src[goff + 9:goff + 25])
    have = {oid_g.get(struct.unpack_from('<I', r, 1)[0]) for r in refs}
    newv = [g for g in vehicles if g not in have]
    newrefs, newdefs = [], []
    for g in newv:
        base = new_base()
        newrefs.append(b'\x09' + struct.pack('<I', base))
        newdefs.append(_veh_block(base, g))
    vcnt = len(refs) + len(newv)
    edits.append((p2, end, b''.join(refs) + b''.join(newrefs)))
    edits.append((vpos + 10, vpos + 14, struct.pack('<I', vcnt)))
    edits.append((v_size_off, v_size_off + 4, struct.pack('<i', vcnt)))
    if src[-1] != 0x0B:
        raise ValueError('存档结尾标记异常')
    edits.append((len(src) - 1, len(src) - 1, b''.join(newdefs)))

    buf = bytearray(src)
    edits.sort(key=lambda e: e[0], reverse=True)
    prev = len(buf) + 1
    for s, e, nb in edits:
        if e > prev:
            raise ValueError('补丁区间重叠')
        prev = s
        buf[s:e] = nb
    Parser(bytes(buf)).run()  # 完整解析校验，不通过则不会写回
    tmp = target_path + ".wst_tmp"
    with open(tmp, "wb") as f:
        f.write(buf)
    os.replace(tmp, target_path)
    return added_c, len(newv)


def make_backup(path):
    os.makedirs(BACKUP_DIR, exist_ok=True)
    slot = os.path.basename(os.path.dirname(path))
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dst = os.path.join(BACKUP_DIR, f"{slot}_{stamp}.sav")
    shutil.copy2(path, dst)
    return dst


class Card(QFrame):
    def __init__(self, title, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 14, 18, 16)
        lay.setSpacing(10)
        t = QLabel(title)
        t.setObjectName("cardTitle")
        lay.addWidget(t)
        self.body = QVBoxLayout()
        self.body.setSpacing(9)
        lay.addLayout(self.body)


class Studio(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("晃晃人生 · 单机存档管理器 v2.1")
        self.setMinimumSize(720, 580)
        self.resize(780, 620)
        self.slots = []
        self.cur_slot = None
        self.cur_settings = None
        self.donor_path = None
        self.build_ui()
        self.refresh()

    def build_ui(self):
        self.setStyleSheet("""
            QWidget { background:#f4f6fb; color:#1f2733; font-family:'Microsoft YaHei UI','Segoe UI'; font-size:13px; }
            QLabel#header { font-size:20px; font-weight:700; color:#16324f; }
            QLabel#sub { color:#68778c; font-size:12px; }
            QLabel#cardTitle { font-size:14px; font-weight:700; color:#1d4b73; }
            QFrame#card { background:#ffffff; border:1px solid #dfe5ef; border-radius:10px; }
            QTabWidget::pane { border:none; }
            QTabBar::tab { padding:9px 16px; background:#e8edf5; color:#4a5a6e; border-radius:6px; margin-right:4px; }
            QTabBar::tab:selected { background:#2b6cb0; color:#ffffff; font-weight:600; }
            QPushButton { background:#2b6cb0; color:#fff; border:none; border-radius:6px; padding:8px 14px; font-weight:600; }
            QPushButton:hover { background:#245a94; }
            QPushButton:disabled { background:#a8b8cc; }
            QPushButton.secondary { background:#e4ebf5; color:#244b73; }
            QPushButton.secondary:hover { background:#d3dfee; }
            QPushButton.danger { background:#c0564b; }
            QPushButton.success { background:#2f855a; }
            QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QListWidget {
                background:#fff; border:1px solid #cbd5e1; border-radius:6px; padding:6px 8px; selection-background-color:#2b6cb0;
            }
            QStatusBar { background:#e8edf5; color:#4a5a6e; }
            QLabel#note { color:#8a5a00; background:#fff6e0; border:1px solid #f0dca8; border-radius:6px; padding:8px 10px; }
            QLabel#money { font-size:24px; font-weight:700; color:#c2410c; }
            QLabel#unlockStat { font-size:15px; font-weight:600; color:#2f855a; }
        """)
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 14, 18, 10)
        root.setSpacing(12)

        h = QHBoxLayout()
        v = QVBoxLayout()
        v.setSpacing(2)
        v.addWidget(QLabel("晃晃人生 · 单机存档管理器 v2.1", objectName="header"))
        v.addWidget(QLabel("仅用于 Steam 单人离线存档 · 修改前请完全退出游戏", objectName="sub"))
        h.addLayout(v)
        h.addStretch()
        self.slot_combo = QComboBox()
        self.slot_combo.setMinimumWidth(190)
        self.slot_combo.currentIndexChanged.connect(self.on_slot_changed)
        h.addWidget(self.slot_combo)
        btn_ref = QPushButton("刷新", objectName="secondary")
        btn_ref.clicked.connect(self.refresh)
        h.addWidget(btn_ref)
        root.addLayout(h)

        self.tabs = QTabWidget()
        root.addWidget(self.tabs)
        self.tabs.addTab(self.tab_money(), "金钱与统计")
        self.tabs.addTab(self.tab_unlock(), "全服饰 / 全载具")
        self.tabs.addTab(self.tab_settings(), "游戏设置")
        self.tabs.addTab(self.tab_backup(), "备份与恢复")
        self.tabs.addTab(self.tab_about(), "说明")

        self.status = QStatusBar()
        self.status.showMessage("就绪")
        root.addWidget(self.status)

    def tab_money(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 10, 0, 0)
        lay.setSpacing(12)
        c = Card("金钱修改")
        row = QHBoxLayout()
        self.lbl_money = QLabel("0", objectName="money")
        row.addWidget(self.lbl_money)
        row.addStretch()
        c.body.addLayout(row)
        row2 = QHBoxLayout()
        self.money_edit = QSpinBox()
        self.money_edit.setRange(0, 2147483647)
        self.money_edit.setMinimumWidth(150)
        row2.addWidget(QLabel("目标金额："))
        row2.addWidget(self.money_edit)
        b = QPushButton("应用")
        b.clicked.connect(self.apply_money)
        row2.addWidget(b)
        c.body.addLayout(row2)
        quick = QHBoxLayout()
        for amt in (1000, 10000, 50000, 999999):
            qb = QPushButton(f"设为 {amt:,}", objectName="secondary")
            qb.clicked.connect(lambda _, a=amt: (self.money_edit.setValue(a), self.apply_money()))
            quick.addWidget(qb)
        c.body.addLayout(quick)
        lay.addWidget(c)

        c2 = Card("统计与收集计数")
        form = QFormLayout()
        self.stat_edits = {}
        for key, label in [("stat_snowmanDestroyed", "摧毁雪人数量"),
                           ("stat_toxicWasteBarrelsFed", "喂食毒废料桶"),
                           ("stat_candycanes", "糖果杖计数")]:
            sb = QSpinBox()
            sb.setRange(0, 65535)
            self.stat_edits[key] = sb
            form.addRow(label, sb)
        c2.body.addLayout(form)
        bs = QPushButton("应用统计项")
        bs.clicked.connect(self.apply_stats)
        c2.body.addWidget(bs)
        lay.addWidget(c2)
        lay.addStretch()
        return w

    def tab_unlock(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 10, 0, 0)
        lay.setSpacing(12)
        c = Card("当前存档解锁情况")
        self.lbl_unlock = QLabel("服饰 0 件 · 载具 0 辆", objectName="unlockStat")
        c.body.addWidget(self.lbl_unlock)
        lay.addWidget(c)

        c0 = Card("一键解锁全部服饰与载具（内置完整清单）")
        note0 = QLabel(
            "内置《晃晃人生》1.0 版完整清单：服饰 671 件（帽子 323 / 上衣 211 / 裤子 135 / 套装 2）、"
            "载具 117 辆（地面 98 + 太空 19）。点击后会把缺少的服饰与载具直接写入当前存档的衣柜、"
            "车库列表，原有的金钱、统计、已穿服饰全部保留；写入前自动备份。"
        )
        note0.setWordWrap(True)
        note0.setObjectName("note")
        c0.body.addWidget(note0)
        b_unlock = QPushButton("一键解锁全部服饰与载具", objectName="success")
        b_unlock.clicked.connect(self.do_unlock_all)
        c0.body.addWidget(b_unlock)
        lay.addWidget(c0)

        c2 = Card("备选：导入全解锁存档合并（保留你的金钱与统计）")
        note = QLabel(
            "如果以后游戏更新导致内置清单过期，可以导入一份新版本的全解锁存档 PlayerData_1.sav，"
            "本工具会把其中的全服饰/全载具清单合并到你的存档，并自动回填你原来的金钱、统计项；"
            "游戏设置保存在独立文件，不受影响。"
        )
        note.setWordWrap(True)
        note.setObjectName("note")
        c2.body.addWidget(note)
        row = QHBoxLayout()
        self.lbl_donor = QLabel("尚未选择全解锁存档")
        row.addWidget(self.lbl_donor)
        row.addStretch()
        c2.body.addLayout(row)
        row2 = QHBoxLayout()
        b_open = QPushButton("打开全解锁存档下载页", objectName="secondary")
        b_open.clicked.connect(lambda: webbrowser.open(UNLOCK_SAVE_URL))
        b_sel = QPushButton("选择全解锁存档 (.sav)")
        b_sel.clicked.connect(self.choose_donor)
        b_merge = QPushButton("立即合并全解锁", objectName="success")
        b_merge.clicked.connect(self.do_merge)
        for b in (b_open, b_sel, b_merge):
            row2.addWidget(b)
        c2.body.addLayout(row2)
        tip = QLabel(
            "获取方式：点「打开全解锁存档下载页」进入 NexusMods 的「Wobbly Life 100 Save」"
            "（免费，2026-08 更新，适配 1.0 正式版），下载并解压出 PlayerData_1.sav，"
            "再点「选择全解锁存档」。也可使用任意其他适配 1.0 版本的全解锁 PlayerData_1.sav。"
        )
        tip.setWordWrap(True)
        c2.body.addWidget(tip)
        lay.addWidget(c2)
        lay.addStretch()
        return w

    def tab_settings(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 10, 0, 0)
        c = Card("玩家设置 (PlayerSettingsData_1.sav)")
        form = QFormLayout()
        self.set_edits = {}
        fov = QDoubleSpinBox(); fov.setRange(50, 120); fov.setDecimals(1)
        sens = QDoubleSpinBox(); sens.setRange(0.05, 5.0); sens.setDecimals(2)
        vib = QDoubleSpinBox(); vib.setRange(0.0, 1.0); vib.setDecimals(2)
        self.set_edits["fov"] = ("f", fov)
        self.set_edits["sensitivity"] = ("f", sens)
        self.set_edits["controllerVibration"] = ("f", vib)
        form.addRow("视野 FOV", fov)
        form.addRow("鼠标灵敏度", sens)
        form.addRow("手柄震动强度", vib)
        for key, label in [("bLookInvertY", "反转 Y 轴"), ("bUseEasyGrab", "简易抓取"),
                           ("bLockMinimapRotation", "锁定小地图旋转"), ("bCharacterHUDVisible", "显示角色 HUD")]:
            cb = QCheckBox()
            self.set_edits[key] = ("?", cb)
            form.addRow(label, cb)
        c.body.addLayout(form)
        b = QPushButton("应用设置")
        b.clicked.connect(self.apply_settings)
        c.body.addWidget(b)
        lay.addWidget(c)
        lay.addStretch()
        return w

    def tab_backup(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 10, 0, 0)
        c = Card("备份管理")
        self.bak_list = QListWidget()
        c.body.addWidget(self.bak_list)
        row = QHBoxLayout()
        b1 = QPushButton("立即备份", objectName="secondary"); b1.clicked.connect(self.do_backup)
        b2 = QPushButton("恢复选中备份", objectName="danger"); b2.clicked.connect(self.do_restore)
        b3 = QPushButton("打开备份目录", objectName="secondary"); b3.clicked.connect(self.open_backup_dir)
        for b in (b1, b2, b3):
            row.addWidget(b)
        c.body.addLayout(row)
        lay.addWidget(c)
        lay.addStretch()
        return w

    def tab_about(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 10, 0, 0)
        c = Card("关于本工具")
        info = QLabel(
            "本工具直接解析《晃晃人生》的单机存档格式（.NET BinaryFormatter / MS-NRBF），"
            "只改写目标数值，其余字节不动；每次修改前自动备份，可随时一键恢复。\n\n"
            "支持：金钱、统计计数、FOV、灵敏度、手柄震动、Y 轴反转、简易抓取、小地图锁定、"
            "角色 HUD，以及内置完整清单的一键全服饰/全载具解锁（671 件服饰 + 117 辆载具，也可导入全解锁存档合并）。"
        )
        info.setWordWrap(True)
        c.body.addWidget(info)
        lay.addWidget(c)

        c2 = Card("关于移速")
        note = QLabel(
            "角色移速不属于存档数据，是游戏运行时的角色属性，存档里没有对应字段，"
            "因此无法通过离线存档修改器调整。如确需该功能，只能在自己当房主的单人/私房环境"
            "使用游戏内 BepInEx 模组（例如 GitHub 的 DawnModslol-WobblyLife 含移速与 Noclip），"
            "请勿用于公开联机房间。"
        )
        note.setObjectName("note")
        note.setWordWrap(True)
        c2.body.addWidget(note)
        lay.addWidget(c2)
        lay.addStretch()
        return w

    # ---------- 逻辑 ----------
    def refresh(self):
        self.slots = find_slots()
        self.slot_combo.blockSignals(True)
        self.slot_combo.clear()
        for s in self.slots:
            self.slot_combo.addItem(os.path.basename(os.path.dirname(s)), s)
        self.slot_combo.blockSignals(False)
        self.load_slot()
        self.refresh_backups()

    def on_slot_changed(self):
        self.load_slot()

    def load_slot(self):
        idx = self.slot_combo.currentIndex()
        if idx < 0 or idx >= len(self.slots):
            self.cur_slot = None
            self.lbl_money.setText("—")
            self.lbl_unlock.setText("—")
            self.status.showMessage("未找到存档，请先进入游戏创建存档并完全退出")
            return
        self.cur_slot = self.slots[idx]
        self.cur_settings = settings_path_of(self.cur_slot)
        try:
            _, f = locate_fields(self.cur_slot, {"PlayerMiscData": {"money", "stat_snowmanDestroyed",
                                                                   "stat_toxicWasteBarrelsFed", "stat_candycanes"}})
            m = f["PlayerMiscData"]["money"][0]
            self.lbl_money.setText(f"{m:,}")
            self.money_edit.setValue(m)
            for k, sb in self.stat_edits.items():
                sb.setValue(f["PlayerMiscData"][k][0])
            clothes, vehicles = save_counts(self.cur_slot)
            self.lbl_unlock.setText(f"已解锁服饰 {clothes} 件 · 载具 {vehicles} 辆")
        except Exception as e:
            self.status.showMessage(f"读取存档失败：{e}")
            return
        if os.path.exists(self.cur_settings):
            try:
                _, sf = locate_fields(self.cur_settings, {"SavePlayerSettingsData": set(self.set_edits.keys())})
                for key, (fmt, widget) in self.set_edits.items():
                    val = sf["SavePlayerSettingsData"][key][0]
                    if fmt == "?":
                        widget.setChecked(bool(val))
                    else:
                        widget.setValue(float(val))
            except Exception as e:
                self.status.showMessage(f"读取设置失败：{e}")
        self.status.showMessage(f"已加载：{self.cur_slot}")

    def _commit(self, edits, success_msg):
        if not self.cur_slot:
            QMessageBox.warning(self, "提示", "未找到存档")
            return
        try:
            make_backup(self.cur_slot)
            patch_fields(self.cur_slot, edits)
            self.load_slot()
            self.refresh_backups()
            self.status.showMessage(success_msg)
            QMessageBox.information(self, "完成", success_msg)
        except Exception as e:
            QMessageBox.critical(self, "失败", str(e))

    def apply_money(self):
        self._commit([("PlayerMiscData", "money", "i", self.money_edit.value())],
                     f"金钱已修改为 {self.money_edit.value():,}")

    def apply_stats(self):
        self._commit([("PlayerMiscData", k, "H", sb.value()) for k, sb in self.stat_edits.items()],
                     "统计项已更新")

    def apply_settings(self):
        if not self.cur_settings or not os.path.exists(self.cur_settings):
            QMessageBox.warning(self, "提示", "未找到 PlayerSettingsData_1.sav")
            return
        edits = [("SavePlayerSettingsData", k, "?" if fmt == "?" else "f",
                  int(widget.isChecked()) if fmt == "?" else float(widget.value()))
                 for k, (fmt, widget) in self.set_edits.items()]
        try:
            make_backup(self.cur_settings)
            patch_fields(self.cur_settings, edits)
            self.load_slot()
            self.refresh_backups()
            self.status.showMessage("游戏设置已更新")
            QMessageBox.information(self, "完成", "游戏设置已更新")
        except Exception as e:
            QMessageBox.critical(self, "失败", str(e))

    def choose_donor(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择全解锁存档 PlayerData_1.sav", "", "SAV 文件 (*.sav)")
        if not path:
            return
        try:
            clothes, vehicles = save_counts(path)
            self.donor_path = path
            self.lbl_donor.setText(f"已选：{os.path.basename(path)}（服饰 {clothes} 件 · 载具 {vehicles} 辆）")
            self.status.showMessage("全解锁存档校验通过")
        except Exception as e:
            self.donor_path = None
            QMessageBox.critical(self, "校验失败", f"无法解析该存档：{e}")

    def do_merge(self):
        if not self.cur_slot:
            QMessageBox.warning(self, "提示", "未找到当前存档")
            return
        if not self.donor_path:
            QMessageBox.warning(self, "提示", "请先选择一份全解锁存档")
            return
        try:
            dc, dv = save_counts(self.donor_path)
            cc, cv = save_counts(self.cur_slot)
            if dc <= cc and dv <= cv:
                QMessageBox.information(self, "提示", "所选存档的服饰/载具数量不多于当前存档，无需合并")
                return
            if QMessageBox.question(
                self, "确认",
                f"将全服饰/全载具清单合并到当前存档？\n\n"
                f"服饰：{cc} → {dc} 件\n载具：{cv} → {dv} 辆\n\n"
                f"你原有的金钱、统计项与游戏设置会被保留；合并前会自动备份。"
            ) != QMessageBox.Yes:
                return
            make_backup(self.cur_slot)
            merge_unlocked(self.donor_path, self.cur_slot)
            self.load_slot()
            self.refresh_backups()
            QMessageBox.information(self, "完成", "全服饰/全载具已合并，原有的金钱与统计已保留")
        except Exception as e:
            QMessageBox.critical(self, "失败", str(e))

    def do_unlock_all(self):
        if not self.cur_slot:
            QMessageBox.warning(self, "提示", "未找到当前存档")
            return
        try:
            clothes, vehicles = save_counts(self.cur_slot)
        except Exception as e:
            QMessageBox.critical(self, "失败", f"无法读取当前存档：{e}")
            return
        if QMessageBox.question(
            self, "确认",
            f"一键解锁全部服饰与载具？\n\n"
            f"当前：服饰 {clothes} 件（含穿戴）· 载具 {vehicles} 辆\n"
            f"目标：服饰 671 件 · 载具 117 辆\n\n"
            f"原有的金钱、统计项与已穿服饰都会保留，修改前自动备份。\n"
            f"请确认游戏已完全退出，且只用于单人离线存档。"
        ) != QMessageBox.Yes:
            return
        try:
            make_backup(self.cur_slot)
            added_c, added_v = unlock_all_items(self.cur_slot)
            self.load_slot()
            self.refresh_backups()
            msg = f"解锁完成：新增服饰 {added_c} 件、载具 {added_v} 辆"
            self.status.showMessage(msg)
            QMessageBox.information(self, "完成", msg + "\n\n重新进入游戏读取该存档即可看到全部服饰与载具。")
        except Exception as e:
            QMessageBox.critical(self, "失败", f"解锁失败（存档未被修改）：{e}")

    def refresh_backups(self):
        self.bak_list.clear()
        if os.path.isdir(BACKUP_DIR):
            for f in sorted(glob.glob(os.path.join(BACKUP_DIR, "*.sav")), reverse=True):
                self.bak_list.addItem(os.path.basename(f))

    def do_backup(self):
        if not self.cur_slot:
            return
        p = make_backup(self.cur_slot)
        if self.cur_settings and os.path.exists(self.cur_settings):
            make_backup(self.cur_settings)
        self.refresh_backups()
        self.status.showMessage(f"已备份：{os.path.basename(p)}")

    def do_restore(self):
        item = self.bak_list.currentItem()
        if not item or not self.cur_slot:
            QMessageBox.warning(self, "提示", "请先选择备份")
            return
        src = os.path.join(BACKUP_DIR, item.text())
        if QMessageBox.question(self, "确认", f"确定恢复 {item.text()} 到当前存档？") == QMessageBox.Yes:
            shutil.copy2(src, self.cur_slot)
            self.load_slot()
            self.status.showMessage("已恢复备份")

    def open_backup_dir(self):
        os.makedirs(BACKUP_DIR, exist_ok=True)
        os.startfile(BACKUP_DIR)


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    w = Studio()
    w.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
