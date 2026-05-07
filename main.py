import sys
import os
import ctypes
import math
import json
from PyQt6.QtWidgets import (QApplication, QWidget, QPushButton, QFileDialog,
                             QVBoxLayout, QHBoxLayout, QGraphicsDropShadowEffect, QSlider, QLabel,
                             QScrollArea, QFrame)
from PyQt6.QtGui import QImage, QPainter, QColor, QIcon, QPainterPath, QMovie
from PyQt6.QtCore import Qt, QPropertyAnimation, QEasingCurve, QSize, QRectF, QTimer, QPoint, QRect

try:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("phantomlayer_id")
except:
    pass

class ACCENT_POLICY(ctypes.Structure):
    _fields_ = [("AccentState", ctypes.c_uint), ("AccentFlags", ctypes.c_uint),
                ("GradientColor", ctypes.c_uint), ("AnimationId", ctypes.c_uint)]

class WINDOWCOMPOSITIONATTRIBDATA(ctypes.Structure):
    _fields_ = [("Attribute", ctypes.c_int), ("Data", ctypes.POINTER(ctypes.c_int)), ("SizeOfData", ctypes.c_size_t)]

def remove_win11_border(hwnd):
    border_color = ctypes.c_int(0xFFFFFFFE)
    ctypes.windll.dwmapi.DwmSetWindowAttribute(int(hwnd), 34, ctypes.byref(border_color), ctypes.sizeof(border_color))
    corner_pref = ctypes.c_int(1)
    ctypes.windll.dwmapi.DwmSetWindowAttribute(int(hwnd), 33, ctypes.byref(corner_pref), ctypes.sizeof(corner_pref))

def apply_windows_blur(hwnd):
    accent = ACCENT_POLICY()
    accent.AccentState = 3
    accent.GradientColor = 0x10FFFFFF
    data = WINDOWCOMPOSITIONATTRIBDATA()
    data.Attribute = 19
    data.Data = ctypes.cast(ctypes.pointer(accent), ctypes.POINTER(ctypes.c_int))
    data.SizeOfData = ctypes.sizeof(accent)
    ctypes.windll.user32.SetWindowCompositionAttribute(int(hwnd), ctypes.byref(data))
    remove_win11_border(hwnd)

GLASS_CSS = """
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
            stop:0 rgba(255, 255, 255, 0.20),
            stop:0.25 rgba(255, 255, 255, 0.05),
            stop:0.7 rgba(255, 255, 255, 0.01),
            stop:1 rgba(255, 255, 255, 0.00));
    border-radius: 10px;
    border-top: 1px solid rgba(255, 255, 255, 0.8);
    border-left: 1px solid rgba(255, 255, 255, 0.5);
    border-right: 1px solid rgba(255, 255, 255, 0.05);
    border-bottom: 1px solid rgba(255, 255, 255, 0.02);
"""

def make_glass_window(w, h, flags=None):
    win = QWidget()
    f = Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
    if flags:
        f = flags
    win.setWindowFlags(f)
    win.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    win.setFixedSize(w, h)

    container = QWidget(win)
    container.setObjectName("GlassContainer")
    container.setGeometry(0, 0, w, h)
    container.setStyleSheet(f"#GlassContainer {{ {GLASS_CSS} }}")

    def _on_show(event, _win=win):
        QTimer.singleShot(0, lambda: apply_windows_blur(_win.winId()))

    win._orig_show_event = win.showEvent
    win.showEvent = lambda e: (_on_show(e), win._orig_show_event(e))

    return win, container


class AnimatedButton(QPushButton):
    def __init__(self, icon_name, size=35, parent=None, is_red=False):
        super().__init__(parent)
        self.setFixedSize(size + 14, size + 14)
        script_dir = os.path.dirname(os.path.abspath(__file__))
        self.setIcon(QIcon(os.path.join(script_dir, icon_name)))
        self.base_size = size
        self.setIconSize(QSize(self.base_size, self.base_size))
        self.is_red = is_red

        hov_col = "rgba(255, 60, 60, 0.4)" if is_red else "rgba(255, 255, 255, 0.2)"
        pre_col = "rgba(255, 60, 60, 0.2)" if is_red else "rgba(255, 255, 255, 0.08)"
        glow_col = QColor(255, 60, 60, 100) if is_red else QColor(255, 255, 255, 100)
        hov_glow_col = QColor(255, 60, 60, 220) if is_red else QColor(255, 255, 255, 220)

        self.setStyleSheet(f"""
            QPushButton {{ background: transparent; border: none; border-radius: 8px; }}
            QPushButton:hover {{ background-color: {hov_col}; }}
            QPushButton:pressed {{ background-color: {pre_col}; }}
        """)

        self.glow = QGraphicsDropShadowEffect(self)
        self.glow.setOffset(0, 0)
        self.glow.setBlurRadius(8)
        self.glow.setColor(glow_col)
        self.setGraphicsEffect(self.glow)

        self._animation = QPropertyAnimation(self, b"iconSize")
        self._animation.setDuration(150)
        self._animation.setEasingCurve(QEasingCurve.Type.OutQuad)
        self.hov_glow_col = hov_glow_col
        self.glow_col = glow_col

    def enterEvent(self, event):
        self._animation.setEndValue(QSize(self.base_size + 4, self.base_size + 4))
        self._animation.start()
        self.glow.setColor(self.hov_glow_col)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._animation.setEndValue(QSize(self.base_size, self.base_size))
        self._animation.start()
        self.glow.setColor(self.glow_col)
        super().leaveEvent(event)


class ActionButton(AnimatedButton):
    def __init__(self, icon_name, size=18, parent=None, action="none", is_red=False):
        super().__init__(icon_name, size, parent, is_red)
        self.action = action
        self.overlay_ref = None
        self.old_pos = None
        self.press_pos = None

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.old_pos = event.globalPosition().toPoint()
            self.press_pos = self.old_pos
            overlay = self.overlay_ref
            if overlay and hasattr(overlay, 'settings_menu') and overlay.settings_menu.isVisible():
                if self.action in ["resize", "rotate"]:
                    overlay.settings_menu.hide()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.old_pos:
            delta = event.globalPosition().toPoint() - self.old_pos
            overlay = self.overlay_ref
            if overlay:
                if self.action == "resize":
                    overlay.do_resize(delta.x(), delta.y())
                elif self.action == "rotate":
                    overlay.do_drag_rotate(delta.x())
            self.old_pos = event.globalPosition().toPoint()

    def mouseReleaseEvent(self, event):
        if self.old_pos and self.press_pos:
            delta = event.globalPosition().toPoint() - self.press_pos
            if delta.manhattanLength() < 5:
                super().mouseReleaseEvent(event)
        self.old_pos = None
        self.press_pos = None


class SettingsMenu(QWidget):
    """Glass settings panel."""

    def __init__(self, overlay):
        super().__init__()
        self.overlay = overlay

        W, H = 140, 130
        self.setWindowFlags(Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(W, H)
        apply_windows_blur(self.winId())

        self.container = QWidget(self)
        self.container.setObjectName("SM")
        self.container.setGeometry(0, 0, W, H)
        self.container.setStyleSheet(f"#SM {{ {GLASS_CSS} }}")

        layout = QVBoxLayout(self.container)
        layout.setContentsMargins(12, 8, 12, 10)
        layout.setSpacing(2)

        def lbl(text):
            l = QLabel(text)
            l.setStyleSheet("color: white; font-size: 11px; font-weight: 500; font-family: sans-serif; background: transparent; border: none;")
            return l

        layout.addWidget(lbl("Opacity:"))
        self.slider = self._make_slider(10, 100, int(overlay.opacity * 100), self.change_opacity)
        layout.addWidget(self.slider)

        layout.addWidget(lbl("Rotation:"))
        self.rot_slider = self._make_slider(0, 360, int(overlay.rotation), self.change_rotation)
        layout.addWidget(self.rot_slider)

        layout.addWidget(lbl("Radius:"))
        self.rad_slider = self._make_slider(0, 150, overlay.corner_radius, self.change_radius)
        layout.addWidget(self.rad_slider)

    def _make_slider(self, lo, hi, val, slot):
        s = QSlider(Qt.Orientation.Horizontal)
        s.setRange(lo, hi)
        s.setValue(val)
        s.setStyleSheet("""
            QSlider { background: transparent; border: none; }
            QSlider::groove:horizontal { border-radius: 2px; height: 4px; background: rgba(255,255,255,0.3); }
            QSlider::handle:horizontal { background: white; width: 12px; height: 12px; margin: -4px 0; border-radius: 6px; }
        """)
        s.valueChanged.connect(slot)
        return s

    def show_above(self, toolbar_global_pos):
        self.move(toolbar_global_pos.x() - 10, toolbar_global_pos.y() - self.height() - 8)
        self.show()
        self.raise_()

    def change_opacity(self, val):
        self.overlay.opacity = val / 100.0
        self.overlay.update()

    def change_rotation(self, val):
        self.overlay.raw_rotation = val
        self.overlay.rotation = val
        self.overlay.update_geometry()

    def change_radius(self, val):
        self.overlay.corner_radius = val
        self.overlay.update()


# ─── Save Menu ────────────────────────────────────────────────────────────────
class SaveMenu(QWidget):
    """Glass save/load panel attached to the save button in ControlPanel."""

    @staticmethod
    def _get_saves_path():
        """Returns path to saves.json next to the exe (or script) — survives PyInstaller."""
        if getattr(sys, "frozen", False):
            # Running as PyInstaller bundle — save next to the .exe
            base = os.path.dirname(sys.executable)
        else:
            base = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(base, "saves.json")

    SAVES_FILE = ""  # unused, kept for compat

    def __init__(self, control_panel):
        super().__init__()
        self.control_panel = control_panel
        self.saves = []

        W, H = 210, 240
        self.setWindowFlags(
            Qt.WindowType.Tool |
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(W, H)

        self.container = QWidget(self)
        self.container.setObjectName("SaveMenuC")
        self.container.setGeometry(0, 0, W, H)
        self.container.setStyleSheet(f"#SaveMenuC {{ {GLASS_CSS} }}")

        main_layout = QVBoxLayout(self.container)
        main_layout.setContentsMargins(8, 8, 8, 8)
        main_layout.setSpacing(5)

        # Saves list (scrollable)
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setStyleSheet("""
            QScrollArea { background: transparent; border: none; }
            QScrollBar:vertical { background: transparent; width: 4px; }
            QScrollBar::handle:vertical { background: rgba(255,255,255,0.4); border-radius: 2px; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
        """)
        self.list_widget = QWidget()
        self.list_widget.setStyleSheet("background: transparent;")
        self.list_layout = QVBoxLayout(self.list_widget)
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.list_layout.setSpacing(0)  # spacing handled by dividers
        self.list_layout.addStretch()
        self.scroll_area.setWidget(self.list_widget)
        main_layout.addWidget(self.scroll_area, 1)

        # Divider before save button
        div = QFrame()
        div.setFrameShape(QFrame.Shape.HLine)
        div.setStyleSheet("background: rgba(255,255,255,0.15); border: none; max-height: 1px;")
        main_layout.addWidget(div)

        # Bottom: only Save button (full width)
        self.btn_save = QPushButton("  Save")
        script_dir = os.path.dirname(os.path.abspath(__file__))
        save_icon_path = os.path.join(script_dir, "save.png")
        if os.path.exists(save_icon_path):
            self.btn_save.setIcon(QIcon(save_icon_path))
            self.btn_save.setIconSize(QSize(14, 14))
        self.btn_save.setStyleSheet("""
            QPushButton {
                color: white; font-size: 11px; font-weight: 600; font-family: sans-serif;
                background: rgba(255,255,255,0.15); border: 1px solid rgba(255,255,255,0.3);
                border-radius: 6px; padding: 5px 10px;
            }
            QPushButton:hover { background: rgba(255,255,255,0.25); }
            QPushButton:pressed { background: rgba(255,255,255,0.1); }
        """)
        self.btn_save.clicked.connect(self.do_save)
        main_layout.addWidget(self.btn_save)

        QTimer.singleShot(0, lambda: apply_windows_blur(self.winId()))
        self._load_from_disk()

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, self.raise_)

    def _saves_path(self):
        return self._get_saves_path()

    def _persist(self):
        try:
            with open(self._saves_path(), "w", encoding="utf-8") as fp:
                json.dump(self.saves, fp, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Auto-save error: {e}")

    def _load_from_disk(self):
        path = self._saves_path()
        if not os.path.exists(path):
            return
        try:
            with open(path, "r", encoding="utf-8") as fp:
                data = json.load(fp)
            self.saves = data
            for i, s in enumerate(self.saves):
                self._add_save_row(s["name"], i)
        except Exception as e:
            print(f"Auto-load error: {e}")

    def show_below(self, btn_global_pos):
        self.move(btn_global_pos.x() - self.width() // 2, btn_global_pos.y() + 8)
        self.show()
        self.raise_()

    def do_save(self):
        idx = len(self.saves)
        default_name = f"Save {idx + 1}"
        save_data = []
        for o in self.control_panel.overlays:
            save_data.append({
                "path": o.image_path,
                "x": o.x(), "y": o.y(),
                "img_w": o.img_w, "img_h": o.img_h,
                "opacity": o.opacity,
                "corner_radius": o.corner_radius,
                "rotation": o.rotation,
                "raw_rotation": o.raw_rotation,
                "flip_h": o.flip_h, "flip_v": o.flip_v,
                "is_gif": o.is_gif,
            })
        self.saves.append({"name": default_name, "data": save_data})
        self._add_save_row(default_name, idx, start_editing=True)
        self._persist()

    def _add_save_row(self, name, idx, start_editing=False):
        from PyQt6.QtWidgets import QLineEdit, QStackedWidget

        wrapper = QWidget()
        wrapper.setStyleSheet("background: transparent;")
        wrapper_v = QVBoxLayout(wrapper)
        wrapper_v.setContentsMargins(0, 0, 0, 0)
        wrapper_v.setSpacing(0)

        # Thin top divider between rows (skip for first item)
        if self.list_layout.count() > 1:
            sep = QFrame()
            sep.setFrameShape(QFrame.Shape.HLine)
            sep.setFixedHeight(1)
            sep.setStyleSheet("background: rgba(255,255,255,0.10); border: none;")
            wrapper_v.addWidget(sep)

        row = QWidget()
        row.setStyleSheet("background: transparent;")
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(0, 3, 0, 3)
        row_layout.setSpacing(4)

        # Stacked: label / editor
        stack = QStackedWidget()
        stack.setStyleSheet("background: transparent; border: none;")
        stack.setFixedHeight(20)

        # Use a subclass for double-click rename
        save_menu_ref = self
        committed = [False]

        class CommitLineEdit(QLineEdit):
            def focusOutEvent(self_ed, ev):
                if not committed[0]:
                    committed[0] = True
                    new_name = self_ed.text().strip() or lbl.text()
                    lbl.setText(new_name)
                    if idx < len(save_menu_ref.saves):
                        save_menu_ref.saves[idx]["name"] = new_name
                        save_menu_ref._persist()
                    stack.setCurrentIndex(0)
                    QTimer.singleShot(50, lambda: committed.__setitem__(0, False))
                super().focusOutEvent(ev)

        class DblLabel(QLabel):
            def mouseDoubleClickEvent(self_lbl, ev):
                ed.setText(self_lbl.text())
                stack.setCurrentIndex(1)
                ed.selectAll()
                ed.setFocus()

        lbl = DblLabel(name)
        lbl.setStyleSheet("color: white; font-size: 11px; font-family: sans-serif; background: transparent; border: none;")

        ed = CommitLineEdit(name)
        ed.setStyleSheet("""
            QLineEdit {
                color: white; font-size: 11px; font-family: sans-serif;
                background: rgba(255,255,255,0.15); border: 1px solid rgba(255,255,255,0.4);
                border-radius: 3px; padding: 1px 4px;
            }
        """)

        def commit(_lbl=lbl, _ed=ed, _idx=idx, _stack=stack):
            if committed[0]:
                return
            committed[0] = True
            new_name = _ed.text().strip() or _lbl.text()
            _lbl.setText(new_name)
            if _idx < len(save_menu_ref.saves):
                save_menu_ref.saves[_idx]["name"] = new_name
                save_menu_ref._persist()
            _stack.setCurrentIndex(0)
            QTimer.singleShot(50, lambda: committed.__setitem__(0, False))

        ed.returnPressed.connect(commit)

        stack.addWidget(lbl)   # index 0
        stack.addWidget(ed)    # index 1
        stack.setCurrentIndex(0)

        row_layout.addWidget(stack, 1)

        script_dir = os.path.dirname(os.path.abspath(__file__))

        # Load button — icon only
        btn_load = QPushButton()
        upload_icon_path = os.path.join(script_dir, "upload.png")
        if os.path.exists(upload_icon_path):
            btn_load.setIcon(QIcon(upload_icon_path))
            btn_load.setIconSize(QSize(13, 13))
        btn_load.setFixedSize(22, 22)
        btn_load.setToolTip("Load this save")
        btn_load.setStyleSheet("""
            QPushButton {
                background: rgba(255,255,255,0.12); border: 1px solid rgba(255,255,255,0.2);
                border-radius: 4px; padding: 2px;
            }
            QPushButton:hover { background: rgba(255,255,255,0.25); }
            QPushButton:pressed { background: rgba(255,255,255,0.08); }
        """)
        btn_load.clicked.connect(lambda _, i=idx: self._restore_save(i))
        row_layout.addWidget(btn_load)

        # Delete button — trash icon
        btn_del = QPushButton()
        delete_icon_path = os.path.join(script_dir, "delete2.png")
        if os.path.exists(delete_icon_path):
            btn_del.setIcon(QIcon(delete_icon_path))
            btn_del.setIconSize(QSize(13, 13))
        btn_del.setFixedSize(22, 22)
        btn_del.setToolTip("Delete this save")
        btn_del.setStyleSheet("""
            QPushButton {
                background: rgba(255,255,255,0.12); border: 1px solid rgba(255,255,255,0.2);
                border-radius: 4px; padding: 2px;
            }
            QPushButton:hover { background: rgba(255,60,60,0.35); border: 1px solid rgba(255,80,80,0.4); }
            QPushButton:pressed { background: rgba(255,60,60,0.15); }
        """)
        btn_del.clicked.connect(lambda _, w=wrapper, i=idx: self._delete_save(w, i))
        row_layout.addWidget(btn_del)

        wrapper_v.addWidget(row)

        count = self.list_layout.count()
        self.list_layout.insertWidget(count - 1, wrapper)

        if start_editing:
            stack.setCurrentIndex(1)
            ed.selectAll()
            ed.setFocus()

    def _restore_save(self, idx):
        if idx >= len(self.saves):
            return
        self.control_panel.clear_all()
        for item in self.saves[idx]["data"]:
            o = Overlay(item["path"], self.control_panel)
            o.move(item["x"], item["y"])
            o.img_w = item["img_w"]
            o.img_h = item["img_h"]
            o.target_w = item["img_w"]
            o.target_h = item["img_h"]
            o.opacity = item["opacity"]
            o.corner_radius = item["corner_radius"]
            o.rotation = item["rotation"]
            o.raw_rotation = item["raw_rotation"]
            o.flip_h = item["flip_h"]
            o.flip_v = item["flip_v"]
            o.update_geometry()
            o.show()
            self.control_panel.overlays.append(o)
        self.hide()

    def _delete_save(self, wrapper_widget, idx):
        """Remove a save entry by index and rebuild indices."""
        if idx >= len(self.saves):
            return
        self.saves.pop(idx)
        self._persist()
        # Rebuild the entire list UI from scratch
        while self.list_layout.count() > 1:
            item = self.list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for i, s in enumerate(self.saves):
            self._add_save_row(s["name"], i)

    def do_load(self):
        f, _ = QFileDialog.getOpenFileName(None, "Load Saves", "", "JSON (*.json)")
        if not f:
            return
        try:
            with open(f, "r", encoding="utf-8") as fp:
                data = json.load(fp)
            while self.list_layout.count() > 1:
                item = self.list_layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
            self.saves = data
            for i, s in enumerate(self.saves):
                self._add_save_row(s["name"], i)
            self._persist()
        except Exception as e:
            print(f"Load error: {e}")


# ─── Glass Toolbar ────────────────────────────────────────────────────────────
class GlassToolbar(QWidget):
    """Glass toolbar with settings, layer up/down, duplicate, rotate, resize, delete."""

    def __init__(self, overlay):
        super().__init__()

        W, H = 238, 42
        self.setWindowFlags(Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(W, H)
        apply_windows_blur(self.winId())

        self.container = QWidget(self)
        self.container.setObjectName("TB")
        self.container.setGeometry(0, 0, W, H)
        self.container.setStyleSheet(f"#TB {{ {GLASS_CSS} }}")

        tb_layout = QHBoxLayout(self.container)
        tb_layout.setContentsMargins(6, 5, 6, 5)
        tb_layout.setSpacing(1)

        self.btn_settings = ActionButton("settings.png", size=18, action="settings")
        self.btn_settings.clicked.connect(overlay.toggle_settings)

        # Layer up / down (left of settings)
        self.btn_layer_up = ActionButton("layer_up.png", size=22, action="layer_up")
        self.btn_layer_up.clicked.connect(overlay.layer_up)

        self.btn_layer_down = ActionButton("layer_down.png", size=22, action="layer_down")
        self.btn_layer_down.clicked.connect(overlay.layer_down)

        self.btn_duplicate = ActionButton("duplicate.png", size=18, action="duplicate")
        self.btn_duplicate.clicked.connect(overlay.duplicate)

        self.btn_rotate = ActionButton("rotate.png", size=19, action="rotate")
        self.btn_rotate.clicked.connect(overlay.do_click_rotate)

        self.btn_delete = ActionButton("delete.png", size=20, action="delete", is_red=False)
        self.btn_delete.clicked.connect(overlay.delete_overlay)

        self.btn_resize = ActionButton("resize.png", size=21, action="resize")

        for btn in [self.btn_layer_up, self.btn_layer_down, self.btn_settings,
                    self.btn_duplicate, self.btn_rotate, self.btn_delete, self.btn_resize]:
            btn.overlay_ref = overlay
            tb_layout.addWidget(btn)


# ─── Overlay ──────────────────────────────────────────────────────────────────
class Overlay(QWidget):
    def __init__(self, image_path, control_panel):
        super().__init__()
        self.control_panel = control_panel
        self.image_path = image_path
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint |
                            Qt.WindowType.Tool | Qt.WindowType.NoDropShadowWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        remove_win11_border(self.winId())

        # Detect GIF
        self.is_gif = image_path.lower().endswith(".gif")
        self.movie = None
        self._gif_frame = None

        if self.is_gif:
            self.img = QImage()  # placeholder
            self.movie = QMovie(image_path)
            self.movie.frameChanged.connect(self._on_gif_frame)
            self.movie.start()
            # Get size from first frame
            first = self.movie.currentImage()
            if not first.isNull():
                self.img = first
        else:
            self.img = QImage(image_path)

        self.opacity = 1.0
        self.corner_radius = 0
        self.raw_rotation = 0
        self.rotation = 0
        self.target_w = 250
        self.target_h = 200
        self.img_w = 250
        self.img_h = 200
        self.flip_h = self.flip_v = self.locked = False
        self.old_pos = None
        self.padding_bottom = 0

        # Auto-size to image natural size (capped)
        if not self.img.isNull():
            nw, nh = self.img.width(), self.img.height()
            max_dim = 400
            scale = min(max_dim / max(nw, nh, 1), 1.0)
            self.img_w = self.target_w = max(20, int(nw * scale))
            self.img_h = self.target_h = max(20, int(nh * scale))

        screen = QApplication.primaryScreen().geometry()
        self.move(screen.center().x() - self.img_w // 2,
                  screen.center().y() - self.img_h // 2)

        self.settings_menu = SettingsMenu(self)
        self.toolbar = GlassToolbar(self)

        self.update_geometry()
        QTimer.singleShot(15, self._show_toolbar)
        QTimer.singleShot(50, lambda: remove_win11_border(self.winId()))

    def _on_gif_frame(self, frame_number):
        self.img = self.movie.currentImage()
        self.update()

    def _show_toolbar(self):
        self._reposition_toolbar()
        self.toolbar.show()

    def _reposition_toolbar(self):
        if not hasattr(self, 'toolbar'):
            return
        tw = self.toolbar.width()
        gap = 6
        br = self.mapToGlobal(QPoint(self.width(), self.height()))
        self.toolbar.move(br.x() - tw - gap, br.y() + gap)

    def update_geometry(self):
        rad = math.radians(self.rotation)
        cos_a = abs(math.cos(rad))
        sin_a = abs(math.sin(rad))
        new_w = int(self.img_w * cos_a + self.img_h * sin_a)
        new_h = int(self.img_w * sin_a + self.img_h * cos_a)
        self.resize(max(120, new_w), max(80, new_h) + self.padding_bottom)
        self.update()

    def do_resize(self, dx, dy):
        self.target_w += dx
        self.target_h += dy
        self.flip_h = (self.target_w < 0)
        self.flip_v = (self.target_h < 0)
        self.img_w = max(20, abs(self.target_w))
        self.img_h = max(20, abs(self.target_h))
        self.update_geometry()

    def do_drag_rotate(self, dx):
        self.raw_rotation = (self.raw_rotation + dx) % 360
        snap_margin = 10
        snapped = False
        for angle in [0, 90, 180, 270, 360]:
            diff = abs(self.raw_rotation - angle)
            if diff < snap_margin or abs(diff - 360) < snap_margin:
                self.rotation = angle % 360
                snapped = True
                break
        if not snapped:
            self.rotation = self.raw_rotation
        if self.settings_menu.isVisible():
            self.settings_menu.rot_slider.blockSignals(True)
            self.settings_menu.rot_slider.setValue(int(self.rotation))
            self.settings_menu.rot_slider.blockSignals(False)
        self.update_geometry()

    def do_click_rotate(self):
        self.raw_rotation = (self.rotation + 90) % 360
        self.rotation = self.raw_rotation
        if self.settings_menu.isVisible():
            self.settings_menu.rot_slider.blockSignals(True)
            self.settings_menu.rot_slider.setValue(int(self.rotation))
            self.settings_menu.rot_slider.blockSignals(False)
        self.update_geometry()

    def duplicate(self):
        """Create a copy of this overlay, offset by 20px."""
        o = Overlay(self.image_path, self.control_panel)
        o.move(self.x() + 20, self.y() + 20)
        o.img_w = self.img_w
        o.img_h = self.img_h
        o.target_w = self.target_w
        o.target_h = self.target_h
        o.opacity = self.opacity
        o.corner_radius = self.corner_radius
        o.rotation = self.rotation
        o.raw_rotation = self.raw_rotation
        o.flip_h = self.flip_h
        o.flip_v = self.flip_v
        o.update_geometry()
        o.show()
        self.control_panel.overlays.append(o)

    def layer_up(self):
        """Raise this overlay above the next one in the stack."""
        overlays = self.control_panel.overlays
        idx = overlays.index(self) if self in overlays else -1
        if idx < len(overlays) - 1:
            overlays[idx], overlays[idx + 1] = overlays[idx + 1], overlays[idx]
        self.raise_()
        self.toolbar.raise_()

    def layer_down(self):
        """Lower this overlay below the previous one in the stack."""
        overlays = self.control_panel.overlays
        idx = overlays.index(self) if self in overlays else -1
        if idx > 0:
            overlays[idx], overlays[idx - 1] = overlays[idx - 1], overlays[idx]
            overlays[idx].raise_()
            overlays[idx].toolbar.raise_()
        else:
            self.lower()

    def delete_overlay(self):
        self.settings_menu.close()
        self.toolbar.close()
        if self in self.control_panel.overlays:
            self.control_panel.overlays.remove(self)
        if self.movie:
            self.movie.stop()
        self.close()

    def toggle_settings(self):
        if self.settings_menu.isVisible():
            self.settings_menu.hide()
        else:
            self.settings_menu.show_above(self.toolbar.pos())

    def resizeEvent(self, event):
        self._reposition_toolbar()

    def set_locked(self, lock):
        self.locked = lock
        self.setWindowFlag(Qt.WindowType.WindowTransparentForInput, lock)
        if lock:
            self.toolbar.hide()
            self.settings_menu.hide()
        else:
            self._reposition_toolbar()
            self.toolbar.show()
        self.show()

    def paintEvent(self, event):
        if self.img.isNull():
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setOpacity(self.opacity)
        cx = self.width() / 2
        cy = (self.height() - self.padding_bottom) / 2
        painter.translate(cx, cy)
        painter.rotate(self.rotation)
        target_rect = QRectF(-self.img_w / 2, -self.img_h / 2, self.img_w, self.img_h)
        path = QPainterPath()
        path.addRoundedRect(target_rect, self.corner_radius, self.corner_radius)
        painter.setClipPath(path)
        painter.drawImage(target_rect, self.img.mirrored(self.flip_h, self.flip_v))
        painter.resetTransform()

    def mousePressEvent(self, event):
        if not self.locked:
            self.old_pos = event.globalPosition().toPoint()

    def mouseMoveEvent(self, event):
        if not self.locked and self.old_pos:
            delta = event.globalPosition().toPoint() - self.old_pos
            self.move(self.x() + delta.x(), self.y() + delta.y())
            self.old_pos = event.globalPosition().toPoint()
            self._reposition_toolbar()
            if self.settings_menu.isVisible():
                self.settings_menu.show_above(self.toolbar.pos())

    def mouseReleaseEvent(self, event):
        self.old_pos = None

    def closeEvent(self, event):
        self.settings_menu.close()
        self.toolbar.close()
        super().closeEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        # Re-apply no-border every time the window is shown (fixes rounded corners after hide/show)
        QTimer.singleShot(0, lambda: remove_win11_border(self.winId()))
        QTimer.singleShot(50, lambda: remove_win11_border(self.winId()))


# ─── Control Panel ────────────────────────────────────────────────────────────
class ControlPanel(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowIcon(QIcon(os.path.join(os.path.dirname(__file__), "logo.ico")))
        self.setAcceptDrops(True)  # Enable drag-and-drop
        apply_windows_blur(self.winId())

        self.overlays = []
        self.is_locked = False
        self.setFixedSize(320, 110)
        self.old_pos = None

        self.container = QWidget(self)
        self.container.setObjectName("LiquidGlass")
        self.container.setGeometry(0, 0, 320, 110)
        self.container.setStyleSheet(f"#LiquidGlass {{ {GLASS_CSS} }}")

        main_v_layout = QVBoxLayout(self.container)
        main_v_layout.setContentsMargins(0, 0, 0, 0)
        main_v_layout.setSpacing(0)

        self.header_widget = QWidget()
        self.header_widget.setFixedHeight(43)
        self.header_widget.setStyleSheet("border-bottom: 1.4px solid rgba(255, 255, 255, 0.1); background: transparent;")

        header_layout = QHBoxLayout(self.header_widget)
        header_layout.setContentsMargins(10, 0, 10, 0)
        header_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header_layout.addStretch()

        self.btn_hide = AnimatedButton("hide.png", size=14)
        self.btn_hide.clicked.connect(self.showMinimized)
        self.btn_exit = AnimatedButton("exit.png", size=14, is_red=True)
        self.btn_exit.clicked.connect(QApplication.instance().quit)

        header_layout.addWidget(self.btn_hide)
        header_layout.addWidget(self.btn_exit)

        self.body_widget = QWidget()
        self.body_widget.setStyleSheet("background: transparent; border: none;")

        body_layout = QHBoxLayout(self.body_widget)
        body_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        body_layout.setContentsMargins(15, 5, 15, 15)
        body_layout.setSpacing(14)

        self.btn_add = AnimatedButton("add.png", size=30)
        self.btn_add.clicked.connect(self.add_img)

        self.btn_lock = AnimatedButton("lock_off.png", size=30)
        self.btn_lock.clicked.connect(self.toggle_lock)

        self.overlays_visible = True
        self.btn_eye = AnimatedButton("eye_show.png", size=30)
        self.btn_eye.clicked.connect(self.toggle_visibility)

        self.btn_clear = AnimatedButton("clear.png", size=30)
        self.btn_clear.clicked.connect(self.clear_all)

        # Save button (right of clear)
        self.btn_save = AnimatedButton("save.png", size=30)
        self.btn_save.clicked.connect(self.toggle_save_menu)

        body_layout.addWidget(self.btn_add)
        body_layout.addWidget(self.btn_lock)
        body_layout.addWidget(self.btn_eye)
        body_layout.addWidget(self.btn_clear)
        body_layout.addWidget(self.btn_save)

        main_v_layout.addWidget(self.header_widget)
        main_v_layout.addWidget(self.body_widget)

        # Save menu (hidden by default)
        self.save_menu = SaveMenu(self)

    # ── Drag-and-drop ──────────────────────────────────────────────────────────
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            for url in urls:
                path = url.toLocalFile()
                if path.lower().endswith((".png", ".jpg", ".jpeg", ".gif")):
                    event.acceptProposedAction()
                    return
        event.ignore()

    def dropEvent(self, event):
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                path = url.toLocalFile()
                if path.lower().endswith((".png", ".jpg", ".jpeg", ".gif")):
                    o = Overlay(path, self)
                    o.show()
                    self.overlays.append(o)
            event.acceptProposedAction()

    # ──────────────────────────────────────────────────────────────────────────
    def add_img(self):
        f, _ = QFileDialog.getOpenFileName(self, "Select a photo", "", "Images (*.png *.gif *.jpg *.jpeg)")
        if f:
            o = Overlay(f, self)
            o.show()
            self.overlays.append(o)

    def toggle_lock(self):
        self.is_locked = not self.is_locked
        script_dir = os.path.dirname(os.path.abspath(__file__))
        icon = "lock_on.png" if self.is_locked else "lock_off.png"
        self.btn_lock.setIcon(QIcon(os.path.join(script_dir, icon)))
        for o in self.overlays:
            o.set_locked(self.is_locked)

    def toggle_visibility(self):
        self.overlays_visible = not self.overlays_visible
        script_dir = os.path.dirname(os.path.abspath(__file__))
        icon = "eye_show.png" if self.overlays_visible else "eye_hide.png"
        self.btn_eye.setIcon(QIcon(os.path.join(script_dir, icon)))
        for o in self.overlays:
            if self.overlays_visible:
                o.show()
                if not o.locked:
                    o.toolbar.show()
            else:
                o.hide()
                o.toolbar.hide()
                o.settings_menu.hide()

    def clear_all(self):
        for o in list(self.overlays):
            o.delete_overlay()
        self.overlays.clear()

    def toggle_save_menu(self):
        if self.save_menu.isVisible():
            self.save_menu.hide()
        else:
            self._reposition_save_menu()
            self.save_menu.show()

    def _raise_save_menu(self):
        pass  # no longer needed

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.old_pos = event.globalPosition().toPoint()

    def changeEvent(self, event):
        super().changeEvent(event)

    def mouseMoveEvent(self, event):
        if self.old_pos:
            delta = event.globalPosition().toPoint() - self.old_pos
            self.move(self.x() + delta.x(), self.y() + delta.y())
            self.old_pos = event.globalPosition().toPoint()
            # Keep save menu magnetized to the control panel
            if self.save_menu.isVisible():
                self._reposition_save_menu()

    def mouseReleaseEvent(self, event):
        self.old_pos = None

    def _reposition_save_menu(self):
        """Position save menu below the save button."""
        btn_global = self.btn_save.mapToGlobal(QPoint(self.btn_save.width() // 2, self.btn_save.height()))
        self.save_menu.move(btn_global.x() - self.save_menu.width() // 2, btn_global.y() + 12)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    p = ControlPanel()
    p.show()
    sys.exit(app.exec())