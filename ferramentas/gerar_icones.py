# -*- coding: utf-8 -*-
"""Gera os ícones em icones/. Os de ZIP e RAR são feitos em cada tamanho, para o nome continuar legível."""
import struct
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice, QPointF, QRectF, Qt
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter, QPainterPath, QPen, QPolygonF

ICONES = Path(__file__).resolve().parent.parent / "icones"
TAMANHOS = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)
CORES = {"rar": "#8e2f5c", "zip": "#14507a"}

# Letras ponto a ponto para os ícones pequenos, em que a fonte normal borra
PONTOS = {
    "R": ("###.", "#..#", "###.", "#.#.", "#..#"),
    "A": (".##.", "#..#", "####", "#..#", "#..#"),
    "Z": ("####", "..#.", ".#..", "#...", "####"),
    "I": ("#", "#", "#", "#", "#"),
    "P": ("###.", "#..#", "###.", "#...", "#..."),
}


def desenhar(texto, cor, n):
    img = QImage(n, n, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    u = n / 256
    cor = QColor(cor)

    # Folha com o canto dobrado
    folha = QPolygonF([QPointF(x * u, y * u) for x, y in ((40, 8), (164, 8), (216, 60), (216, 248), (40, 248))])
    p.setPen(QPen(QColor("#8a97a3"), max(1, 6 * u)))
    p.setBrush(QColor("white"))
    p.drawPolygon(folha)
    p.setBrush(QColor("#d3dae0"))
    p.drawPolygon(QPolygonF([QPointF(x * u, y * u) for x, y in ((164, 8), (164, 60), (216, 60))]))

    # Zíper: dentes alternados e puxador
    p.setPen(Qt.NoPen)
    p.setBrush(cor)
    if n >= 32:
        for i in range(6):
            p.drawRect(QRectF((92 if i % 2 else 108) * u, (16 + i * 16) * u, 16 * u, 16 * u))
    else:
        p.drawRect(QRectF(round(96 * u), round(16 * u), max(2, round(24 * u)), round(80 * u)))

    # Faixa com o nome, ocupando toda a largura
    topo, altura = round(116 * u), max(7, round(100 * u))
    faixa = QRectF(0, topo, n, altura)
    p.drawRoundedRect(faixa, 14 * u, 14 * u)
    if n <= 24:
        p.setBrush(QColor("white"))
        p.setRenderHint(QPainter.Antialiasing, False)
        largura = sum(len(PONTOS[c][0]) + 1 for c in texto) - 1
        x, y = (n - largura) // 2, topo + (altura - 5) // 2
        for c in texto:
            for dy, fila in enumerate(PONTOS[c]):
                for dx, ponto in enumerate(fila):
                    if ponto == "#":
                        p.fillRect(x + dx, y + dy, 1, 1, QColor("white"))
            x += len(PONTOS[c][0]) + 1
        p.end()
        return img
    fonte = QFont("Segoe UI", weight=QFont.Black)
    fonte.setPixelSize(100)
    letras = QPainterPath()
    letras.addText(0, 0, fonte, texto)
    r = letras.boundingRect()
    escala = min(n * 0.86 / r.width(), altura * 0.72 / r.height())
    p.translate(faixa.center())
    p.scale(escala, escala)
    p.translate(-r.center())
    p.setBrush(QColor("white"))
    p.drawPath(letras)
    p.end()
    return img


def salvar_ico(imagens, destino):
    pngs = []
    for img in imagens:
        b = QBuffer()
        b.open(QIODevice.WriteOnly)
        img.save(b, "PNG")
        pngs.append(bytes(b.data()))
    cabecalho, posicao = struct.pack("<HHH", 0, 1, len(pngs)), 6 + 16 * len(pngs)
    for img, png in zip(imagens, pngs):
        n = img.width() % 256
        cabecalho += struct.pack("<BBBBHHII", n, n, 0, 0, 1, 32, len(png), posicao)
        posicao += len(png)
    Path(destino).write_bytes(cabecalho + b"".join(pngs))


if __name__ == "__main__":
    app = QGuiApplication([])
    for tipo, cor in CORES.items():
        salvar_ico([desenhar(tipo.upper(), cor, n) for n in TAMANHOS], ICONES / f"{tipo}.ico")
    svg, imagens = QSvgRenderer(str(ICONES / "justipac.svg")), []
    for n in TAMANHOS:
        img = QImage(n, n, QImage.Format_ARGB32)
        img.fill(Qt.transparent)
        p = QPainter(img)
        p.setRenderHint(QPainter.Antialiasing)
        svg.render(p)
        p.end()
        imagens.append(img)
    salvar_ico(imagens, ICONES / "justipac.ico")
    imagens[-1].save(str(ICONES / "justipac.png"))
