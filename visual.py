# -*- coding: utf-8 -*-
"""Ícones, cores e estilo. A paleta é a mesma do JustiEditor e do JustiPDF."""
import re
from pathlib import Path

from PySide6.QtCore import Property, QByteArray, QEasingCurve, QPointF, QPropertyAnimation, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QAbstractButton

PASTA = Path(__file__).resolve().parent
LOGO = PASTA / "icones" / "justipac.png"
AZUL, TINTA = "#1d5fd1", "#33415c"

DESENHOS = {
    "arquivo": "M6 3h8l4 4v14H6z M12 10v7 M8.500 13.500h7",
    "pasta": "M3 19V5h6l2 3h10v11z M12 11v5 M9.500 13.500h5",
    "abrir": "M3 19V5h6l2 3h10v11z",
    "remover": "M5 7h14 M9 7V4h6v3 M7 7l1 13h8l1-13",
    "limpar": "M6 6l12 12 M18 6L6 18",
    "ver": "M2.500 12c3-5 6-7 9.500-7s6.500 2 9.500 7c-3 5-6 7-9.500 7s-6.500-2-9.500-7z M12 9a3 3 0 1 0 0 6a3 3 0 0 0 0-6",
    "soltar": "M12 3v11 M8 10l4 4 4-4 M4 15v5h16v-5",
    "sobre": "M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18 M12 11v6 M12 7.5h.01",
}

ESCURO = False
NOITE = {"#ffffff": "#1b2333", "#26324a": "#e3e9f4", "#e6eaf1": "#2a3449", "#6b778d": "#9aa7bd",
         "#1d5fd1": "#4d8df5", "#f7f9fc": "#212b3e", "#dde3ec": "#313d55", "#7a869b": "#8f9cb3",
         "#e6eefb": "#2c3b58", "#d3e1f8": "#354768", "#dbe7fb": "#2f4470", "#9dbdf0": "#4d71b3",
         "#174fb0": "#3c78d8", "#cfd7e3": "#3b4964", "#5b6880": "#a3b0c6", "#a5afbf": "#66738b",
         "#b3bdcc": "#4a5873", "#8e9bb0": "#64748f", "#d5dce6": "#3b4964", "#33415c": "#d5deed", "#b4bccb": "#56627a"}


def tom(cor):
    return NOITE.get(cor.lower(), cor) if ESCURO else cor


def folha_de_estilo():
    seta = PASTA / "icones" / ("seta_escura.svg" if ESCURO else "seta.svg")
    return re.sub("#[0-9a-f]{6}", lambda m: tom(m.group()), ESTILO).replace("BRANCO", "white").replace(
        "SETA", seta.as_posix())


def _pintar(nome, cor):
    pm = QPixmap(72, 72)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    QSvgRenderer(QByteArray((
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="%s" fill="none" stroke="%s" '
        'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>'
        % (DESENHOS[nome], cor if cor == "#ffffff" else tom(cor))).encode())).render(p)
    p.end()
    pm.setDevicePixelRatio(3)
    return pm


def icone(nome, cor=TINTA):
    i = QIcon(_pintar(nome, cor))
    i.addPixmap(_pintar(nome, "#b4bccb"), QIcon.Mode.Disabled)
    return i


class ChaveTema(QAbstractButton):
    """Chave deslizante: sol no claro, lua no escuro."""

    def __init__(self, escuro):
        super().__init__()
        self.setCheckable(True)
        self.setChecked(escuro)
        self.setFixedSize(52, 26)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setToolTip("Tema claro ou escuro")
        self._pos = 1.0 if escuro else 0.0
        self.anim = QPropertyAnimation(self, b"pos_", self)
        self.anim.setDuration(180)
        self.anim.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self.toggled.connect(self._andar)

    def _andar(self, on):
        self.anim.stop()
        self.anim.setStartValue(self._pos)
        self.anim.setEndValue(1.0 if on else 0.0)
        self.anim.start()

    def _ler(self):
        return self._pos

    def _por(self, v):
        self._pos = v
        self.update()

    pos_ = Property(float, _ler, _por)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        k = self._pos
        a, b = QColor("#dbe7fb"), QColor("#2b3a57")
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(*(int(x + (y - x) * k) for x, y in zip(a.getRgb()[:3], b.getRgb()[:3]))))
        p.drawRoundedRect(QRectF(0, 0, 52, 26), 13, 13)
        c = QPointF(13 + 26 * k, 13)
        p.setBrush(QColor("#ffffff") if k < 0.5 else QColor("#101828"))
        p.drawEllipse(c, 10.5, 10.5)
        if k < 0.5:
            p.setBrush(QColor("#f08a12"))
            p.drawEllipse(c, 3.6, 3.6)
            p.setPen(QPen(QColor("#f08a12"), 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (-.7, .7), (.7, -.7), (-.7, -.7)):
                p.drawLine(c + QPointF(dx, dy) * 5.6, c + QPointF(dx, dy) * 7.4)
        else:
            lua, corte = QPainterPath(), QPainterPath()
            lua.addEllipse(c, 6.2, 6.2)
            corte.addEllipse(c + QPointF(3.2, -2.4), 5.4, 5.4)
            p.setBrush(QColor("#ffd479"))
            p.drawPath(lua.subtracted(corte))


ESTILO = """
QWidget { color:#26324a; font-family:"Segoe UI"; font-size:13px; }
QMainWindow, #corpo { background:#f7f9fc; }
QDialog, QMessageBox { background:#f7f9fc; }
#topo { background:#ffffff; border-bottom:1px solid #e6eaf1; }
#marca { font-size:16px; font-weight:700; }
#aba { border:0; border-bottom:3px solid transparent; padding:14px 16px 11px 16px; font-size:14px; background:transparent; }
#aba:hover, #aba:focus { color:#1d5fd1; }
#aba:checked { color:#1d5fd1; border-bottom-color:#f08a12; font-weight:600; }
#ficha { background:#ffffff; border:1px solid #dde3ec; border-radius:10px; }
#rotulo { color:#6b778d; font-size:12px; }
#fraco { color:#6b778d; }
#sobre_nome { font-size:24px; font-weight:700; }
#sobre_autor { font-size:15px; font-weight:600; margin-top:10px; }
#rodape { background:#ffffff; border-top:1px solid #e6eaf1; }
QListWidget { background:#ffffff; border:1px solid #dde3ec; border-radius:10px; padding:6px; outline:0; }
QTreeWidget { background:#ffffff; border:1px solid #dde3ec; border-radius:10px; padding:4px; outline:0; }
QTreeWidget::item { padding:5px 4px; border:0; }
QTreeWidget::item:hover { background:#e6eefb; color:#26324a; }
QTreeWidget::item:selected { background:#dbe7fb; color:#26324a; }
QHeaderView { background:transparent; }
QHeaderView::section { background:transparent; color:#6b778d; border:0; border-bottom:1px solid #e6eaf1; padding:6px 4px; font-size:12px; }
QLineEdit, QComboBox { background:#ffffff; border:1px solid #cfd7e3; border-radius:7px; padding:7px 9px;
  selection-background-color:#1d5fd1; selection-color:BRANCO; }
QLineEdit:focus, QComboBox:focus, QComboBox:hover { border-color:#1d5fd1; }
QComboBox::drop-down { border:0; width:24px; }
QComboBox::down-arrow { image:url("SETA"); width:11px; height:11px; }
QComboBox QAbstractItemView { background:#ffffff; color:#26324a; border:1px solid #cfd7e3; selection-background-color:#dbe7fb; selection-color:#26324a; outline:0; }
QPushButton { background:#ffffff; border:1px solid #cfd7e3; border-radius:7px; padding:7px 14px; }
QPushButton:hover, QPushButton:focus { background:#e6eefb; border-color:#9dbdf0; }
QPushButton:disabled { color:#a5afbf; }
#principal { background:#1d5fd1; color:BRANCO; border:0; border-radius:8px; padding:11px 30px; font-size:14px; font-weight:600; }
#principal:hover, #principal:focus { background:#174fb0; }
#principal:disabled { background:#b3bdcc; }
#leve { background:transparent; border-color:transparent; }
#leve:hover, #leve:focus { background:#e6eefb; border-color:#9dbdf0; }
#formato { padding:6px 16px 6px 10px; font-weight:600; }
#formato:checked { background:#dbe7fb; border-color:#1d5fd1; color:#1d5fd1; }
QToolButton { border:1px solid transparent; border-radius:7px; padding:6px; background:transparent; }
QToolButton:hover, QToolButton:focus { background:#e6eefb; }
QToolButton:checked { background:#dbe7fb; }
QProgressBar { border:0; border-radius:3px; background:#dde3ec; max-height:6px; }
QProgressBar::chunk { background:#1d5fd1; border-radius:3px; }
QScrollBar:vertical { background:transparent; width:13px; margin:0; }
QScrollBar::handle:vertical { background:#b3bdcc; border-radius:4px; min-height:36px; margin:2px 3px; }
QScrollBar::handle:vertical:hover { background:#8e9bb0; }
QScrollBar:horizontal { background:transparent; height:13px; }
QScrollBar::handle:horizontal { background:#b3bdcc; border-radius:4px; min-width:36px; margin:3px 2px; }
QScrollBar::add-line, QScrollBar::sub-line { width:0; height:0; }
QScrollBar::add-page, QScrollBar::sub-page { background:transparent; }
QToolTip { background:#26324a; color:#ffffff; border:0; padding:5px; }
"""
