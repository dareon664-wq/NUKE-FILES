import os
import sys
import stat
import shutil
import subprocess
import threading
import base64
import json
from pathlib import Path
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPainter, QColor, QPolygonF
from PySide6.QtCore import QPointF
from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QListWidget, QMessageBox, QGridLayout, QFrame)

def targets(args):
    result = []
    protected = [os.environ.get(k) for k in ("WINDIR", "ProgramFiles", "ProgramFiles(x86)", "ProgramData", "USERPROFILE")]
    for raw in args:
        p = Path(raw)
        if not p.is_absolute() or not p.exists():
            raise ValueError(f"Invalid target: {raw}")
        p = Path(os.path.abspath(p))
        resolved = p.resolve(strict=True)
        if p == Path(p.anchor) or resolved == Path(resolved.anchor):
            raise ValueError("Drive roots are protected.")
        for entry in protected:
            if not entry:
                continue
            root = Path(entry).resolve()
            if resolved == root or resolved in root.parents:
                raise ValueError(f"Protected location: {p}")
            if entry != os.environ.get("USERPROFILE") and root in resolved.parents:
                raise ValueError(f"Protected location: {p}")
        if getattr(p.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError(f"Reparse points are not supported: {p}")
        if p not in result:
            result.append(p)
    return [p for p in result if not any(q in p.parents for q in result if q != p)]

def scan(paths, stop):
    total = count = 0
    incomplete = False
    stack = list(paths)
    while stack and not stop.is_set():
        p = stack.pop()
        try:
            s = os.lstat(p)
            if getattr(s, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT or stat.S_ISLNK(s.st_mode):
                incomplete = True
                continue
            if stat.S_ISDIR(s.st_mode):
                with os.scandir(p) as entries:
                    for e in entries:
                        if stop.is_set():
                            break
                        stack.append(e.path)
            else:
                count += 1
                total += s.st_size
        except OSError:
            incomplete = True
    return total, count, incomplete

def size(n):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:,.1f} {unit}"
        n /= 1024

def delete(paths):
    # Pass literal paths as data, never interpolate them into PowerShell source.
    payload = base64.b64encode(json.dumps([str(p) for p in paths]).encode("utf-8")).decode("ascii")
    env = dict(os.environ, NUKE_TARGETS=payload)
    script = """
$ErrorActionPreference = 'Stop'
$items = ConvertFrom-Json ([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($env:NUKE_TARGETS)))
$failed = $false
foreach ($item in @($items)) {
    try {
        $obj = Get-Item -LiteralPath $item -Force
        if ($obj.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Reparse point refused' }
        if ($obj.PSIsContainer) {
            Remove-Item -LiteralPath $item -Recurse -Force -ErrorAction Stop
        } else {
            Remove-Item -LiteralPath $item -Force -ErrorAction Stop
        }
    } catch {
        [Console]::Error.WriteLine("$item : $_")
        $failed = $true
    }
}
if ($failed) { exit 1 }
"""
    exe = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    return subprocess.run([str(exe), "-NoProfile", "-NonInteractive", "-Command", script],
        env=env, capture_output=True, text=True, errors="replace", creationflags=subprocess.CREATE_NO_WINDOW)

class Window(QWidget):
    def __init__(self, paths):
        super().__init__()
        self.paths = paths
        self.stop = threading.Event()
        self.scan_result = None
        self.delete_result = None
        self.busy = False
        self.setWindowTitle("NUKE FILES")
        self.setWindowFlags(Qt.Window | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.resize(760, 510)
        self.setStyleSheet("""
QWidget { color: #f4f4f5; font-family: Segoe UI; font-size: 14px; }
QLabel#title { font-size: 32px; font-weight: 900; color: #ff4545; }
QLabel#muted { color: #aaaab2; }
QListWidget { background: #17171c; border: 1px solid #34343b; padding: 8px; }
QListWidget::item { padding: 5px; }
QPushButton { background: #27272d; border: 1px solid #50505b; padding: 12px; font-weight: 700; }
QPushButton:hover { background: #3a3a42; }
QPushButton#nuke { background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #ff4949,stop:1 #a50012); border: 2px solid #ff6767; font-size: 26px; min-height: 48px; }
QPushButton#nuke:hover { background: #ed1025; }
QPushButton:disabled { color: #888; background: #29292d; border-color: #444; }
QLabel#warning { color: #ff6969; font-weight: 700; padding: 10px; background: #291216; }
""")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 30)
        layout.setSpacing(12)
        header = QHBoxLayout()
        title = QLabel("☢  NUKE FILES", objectName="title")
        header.addWidget(title)
        header.addStretch()
        close = QPushButton("×")
        close.setFixedSize(38, 38)
        close.clicked.connect(self.close)
        header.addWidget(close)
        layout.addLayout(header)
        layout.addWidget(QLabel(f"{len(paths)} selected target(s) · Permanent deletion", objectName="muted"))
        listing = QListWidget()
        for p in paths:
            listing.addItem(("Folder  ·  " if p.is_dir() else "File  ·  ") + str(p))
        listing.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        layout.addWidget(listing, 1)
        stats = QGridLayout()
        self.labels = []
        for i, label in enumerate(("Target size", "Files", "Drive free now", "Estimated free after")):
            stats.addWidget(QLabel(label, objectName="muted"), 0, i)
            value = QLabel("Scanning…")
            value.setStyleSheet("font-size: 20px; font-weight: 700;")
            stats.addWidget(value, 1, i)
            self.labels.append(value)
        layout.addLayout(stats)
        self.drives = sorted({p.anchor for p in paths})
        self.free = None
        try:
            if len(self.drives) == 1:
                self.free = shutil.disk_usage(self.drives[0]).free
        except OSError:
            pass
        self.labels[2].setText(size(self.free) if self.free is not None else "Multiple / unknown")
        layout.addWidget(QLabel("⚠  No Recycle Bin. No undo. Selected items will be permanently deleted.", objectName="warning"))
        self.status = QLabel("Target acquired. Ready when you are.", objectName="muted")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        buttons = QHBoxLayout()
        self.cancel = QPushButton("Cancel")
        self.cancel.clicked.connect(self.close)
        self.nuke = QPushButton("☢   NUKE FILES", objectName="nuke")
        self.nuke.clicked.connect(self.launch)
        self.nuke.setAutoDefault(False)
        buttons.addWidget(self.cancel, 1)
        buttons.addWidget(self.nuke, 3)
        layout.addLayout(buttons)
        self.cancel.setFocus()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(100)
        threading.Thread(target=self.measure, daemon=True).start()

    def paintEvent(self, event):
        w, h = self.width(), self.height()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        shape = QPolygonF([QPointF(x,y) for x,y in [(1,48),(48,1),(w-36,1),(w-1,36),(w-1,h-48),(w-48,h-1),(36,h-1),(1,h-36)]])
        painter.setBrush(QColor("#101014"))
        painter.setPen(QColor("#ed333e"))
        painter.drawPolygon(shape)
        painter.end()

    def measure(self):
        self.scan_result = scan(self.paths, self.stop)

    def launch(self):
        if self.busy:
            return
        try:
            checked = targets([str(p) for p in self.paths])
            if checked != self.paths:
                raise ValueError("Selection changed.")
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, "Target unavailable", str(exc))
            return
        self.busy = True
        self.stop.set()
        self.nuke.setEnabled(False)
        self.cancel.setEnabled(False)
        self.status.setText("OBLITERATING… Please do not interrupt.")
        threading.Thread(target=self.execute, daemon=True).start()

    def execute(self):
        try:
            r = delete(self.paths)
            remaining = [p for p in self.paths if os.path.lexists(p)]
            self.delete_result = (r.returncode == 0 and not remaining, r.stderr or str(remaining))
        except Exception as exc:
            self.delete_result = (False, str(exc))

    def poll(self):
        if self.scan_result is not None:
            total, count, incomplete = self.scan_result
            self.scan_result = None
            if not self.busy:
                prefix = "≥ " if incomplete else ""
                self.labels[0].setText(prefix + size(total))
                self.labels[1].setText(prefix + f"{count:,}")
                self.labels[3].setText("Unknown" if incomplete or self.free is None else "≈ " + size(self.free + total))
        if self.delete_result is not None:
            ok, detail = self.delete_result
            self.delete_result = None
            self.busy = False
            self.cancel.setEnabled(True)
            self.cancel.setText("Close")
            self.status.setText("TARGETS REMOVED." if ok else "Deletion incomplete. Some items may have been removed.")
            if not ok:
                QMessageBox.warning(self, "Deletion incomplete", detail[:5000])
            elif self.free is not None:
                try:
                    gained = shutil.disk_usage(self.drives[0]).free - self.free
                    self.status.setText("TARGETS REMOVED. Net space change: " + ("+" if gained >= 0 else "-") + size(abs(gained)))
                except OSError:
                    pass

    def closeEvent(self, event):
        if self.busy:
            event.ignore()
        else:
            self.stop.set()
            event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    try:
        selected = targets(sys.argv[1:])
        if not selected:
            raise ValueError("Right-click a file or folder in Explorer and choose Nuke Files.")
        window = Window(selected)
        window.show()
        sys.exit(app.exec())
    except (OSError, ValueError) as exc:
        QMessageBox.warning(None, "NUKE FILES", str(exc))
        sys.exit(1)
