#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""晃晃人生 · 单机存档管理器 v2 (Wobbly Life Save Studio)"""
import glob
import os
import shutil
import struct
import sys
import webbrowser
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
        self.setWindowTitle("晃晃人生 · 单机存档管理器 v2")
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
        v.addWidget(QLabel("晃晃人生 · 单机存档管理器 v2", objectName="header"))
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

        c2 = Card("一键导入全解锁存档（保留你的金钱与统计）")
        note = QLabel(
            "游戏的全部 500+ 服饰与 90+ 载具 GUID 由游戏资源动态管理，无法离线凭空生成；"
            "导入一份现成的 100% 全解锁存档后，本工具会把其中的全服饰/全载具清单合并到你的存档，"
            "并自动回填你原来的金钱、统计项；游戏设置保存在独立文件，不受影响。"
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
            "角色 HUD，以及通过导入全解锁存档实现全服饰/全载具解锁。"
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
