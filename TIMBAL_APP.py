#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Timbal Digital – GUI + Fluidsynth + MIDI
Funciona en Windows 10/11 64-bit (Python 3.9-3.12)
"""

# ------------------------------------------------------------------
# 1.  Fluidsynth – carga mínima y segura
# ------------------------------------------------------------------
from pathlib import Path
import os, sys, json, queue, threading

DLL_DIR = Path(__file__).parent / "fluidsynth_dlls"          # carpeta con DLLs
os.add_dll_directory(str(DLL_DIR))                           # Windows loader
os.environ["PYFLUIDSYNTH_LIB"] = str(DLL_DIR / "libfluidsynth-3.dll")

import fluidsynth                                             # <- ya la encuentra

# ------------------------------------------------------------------
# 2.  Dependencias GUI / MIDI / Serial
# ------------------------------------------------------------------
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QLabel,
                             QGridLayout, QPushButton, QStackedWidget, QComboBox,
                             QDialog, QDialogButtonBox, QHBoxLayout, QFileDialog,
                             QMessageBox)
from PyQt5.QtGui import QPalette, QColor
from PyQt5.QtCore import Qt, QTimer

import serial, serial.tools.list_ports
import mido
from mido import Message

# ---------- (widgets auxiliares y motor de audio: SIN CAMBIOS) ----------
class NoteSelectorDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Seleccionar nota")
        lay = QVBoxLayout(self)
        self.combo = QComboBox()
        self.combo.addItems(
            [f"{n}{o}" for o in range(0, 9)
                        for n in "C C# D D# E F F# G G# A A# B".split()])
        lay.addWidget(self.combo)
        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(self.accept); btns.rejected.connect(self.reject)
        lay.addWidget(btns)

    def nota(self): return self.combo.currentText()


class Vu(QWidget):
    def __init__(self):
        super().__init__(); self.setFixedWidth(50)
        lay = QVBoxLayout(self); self.barras = []
        for _ in range(10):
            lbl = QLabel(); lbl.setFixedHeight(10)
            lbl.setStyleSheet("background:#DDD;"); lay.addWidget(lbl)
            self.barras.append(lbl)

    def actualizar(self, vel:int):
        um = vel//13
        for i,b in enumerate(reversed(self.barras)):
            b.setStyleSheet("background:#4CAF50" if i<um<=2
                            else "background:#FFFF00" if 3<=i<um<=5
                            else "background:#FF0000" if 6<=i<um
                            else "background:#DDD")


class SoundEngine:
    def __init__(self, sf2:Path):
        self.fs = fluidsynth.Synth()
        self.q  = queue.Queue()
        self.ok = threading.Event()
        threading.Thread(target=self._setup, args=(sf2,), daemon=True).start()
        threading.Thread(target=self._render, daemon=True).start()

    def _setup(self, sf2):
        for drv in ("wasapi","dsound","winmm"):
            try:
                self.fs.start(driver=drv); print("✔ Fluidsynth driver:",drv); break
            except: continue
        sid = self.fs.sfload(str(sf2)); self.fs.program_select(0,sid,0,0)
        self.ok.set()

    def _render(self):
        while True:
            typ,note,vel = self.q.get()
            if not self.ok.is_set(): continue
            (self.fs.noteon if typ=="on" else self.fs.noteoff)(0,note,vel)

    def disparar(self,msg:Message):
        if msg.type=="note_on" and msg.velocity:
            self.q.put(("on",msg.note,msg.velocity))
        elif msg.type in("note_off","note_on"):
            self.q.put(("off",msg.note,0))

# ---------- GUI principal (idéntica a la que funcionaba) ----------
class DrumPadController(QWidget):
    ...  # (todo el bloque de la GUI y lógica sin cambios)

# ------------------------------------------------------------------
# 3.  Lanzador
# ------------------------------------------------------------------
def main():
    app = QApplication(sys.argv)
    pal = QPalette()
    pal.setColor(QPalette.Window, QColor("#4E342E"))
    pal.setColor(QPalette.WindowText, Qt.white)
    pal.setColor(QPalette.Button, QColor("#8D6E63"))
    pal.setColor(QPalette.ButtonText, Qt.white)
    pal.setColor(QPalette.Highlight, QColor("#A1887F"))
    pal.setColor(QPalette.HighlightedText, Qt.black)
    app.setPalette(pal)

    sf2,_ = QFileDialog.getOpenFileName(None,"Seleccionar SoundFont (.sf2)",
                                        "","SoundFont (*.sf2)")
    if not sf2:
        QMessageBox.critical(None,"Error","No seleccionaste ningún SoundFont.")
        sys.exit(1)

    w = DrumPadController(Path(sf2)); w.resize(800,400); w.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
