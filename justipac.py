# -*- coding: utf-8 -*-
"""Janela do JustiPac.

Uso: justipac.py [--compactar | --extrair] [arquivos e pastas]
Sem a opção, a aba é escolhida pelo tipo dos arquivos.
"""
import ctypes
import json
import os
import sys
import time
from pathlib import Path

from PySide6.QtCore import (QDir, QFileInfo, QLibraryInfo, QLockFile, QObject, QRectF, QSize, Qt, QThread, QTranslator,
                            Signal)
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import (QApplication, QButtonGroup, QComboBox, QDialog, QFileDialog, QFileIconProvider, QFrame,
                               QHBoxLayout, QHeaderView, QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem,
                               QMainWindow, QMessageBox, QProgressBar, QPushButton, QSizePolicy, QStackedWidget, QStyle,
                               QStyledItemDelegate, QToolButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

import motor
import preferencias
import telas_atualizar
import versao
import visual


class Tarefa(QThread):
    progresso = Signal(int, str)
    concluida = Signal(object)
    falhou = Signal(str, bool)
    cancelada = Signal()

    def __init__(self, funcao, pai):
        super().__init__(pai)
        self.controle = motor.Controle(self.progresso.emit)
        self._funcao = funcao

    def run(self):
        try:
            self.concluida.emit(self._funcao(self.controle))
        except motor.Cancelado:
            self.cancelada.emit()
        except motor.SenhaNecessaria as e:
            self.falhou.emit(str(e), True)
        except motor.Erro as e:
            self.falhou.emit(str(e), False)
        except Exception as e:
            self.falhou.emit(f"Erro inesperado: {type(e).__name__}: {e}", False)


class Linha(QStyledItemDelegate):
    """Cada arquivo em duas linhas: nome em cima, pasta e tamanho embaixo."""

    def sizeHint(self, op, idx):
        return QSize(120, 50)

    def paint(self, p, op, idx):
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(op.rect).adjusted(1, 1, -1, -1)
        marcado = op.state & QStyle.StateFlag.State_Selected
        if marcado or op.state & QStyle.StateFlag.State_MouseOver:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(visual.tom("#dbe7fb" if marcado else "#e6eefb")))
            p.drawRoundedRect(r, 7, 7)
        idx.data(Qt.ItemDataRole.DecorationRole).paint(p, int(r.x()) + 10, int(r.y()) + 8, 32, 32)
        caminho, detalhe = Path(idx.data(Qt.ItemDataRole.UserRole)), idx.data(Qt.ItemDataRole.UserRole + 1)
        fonte = QFont(op.font)
        fonte.setPixelSize(12)
        p.setFont(fonte)
        p.setPen(QColor(visual.tom("#6b778d")))
        fm = p.fontMetrics()
        lado = fm.horizontalAdvance(detalhe) + 14
        p.drawText(r.adjusted(0, 0, -12, 0), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, detalhe)
        x, largura = r.x() + 54, int(r.width() - 70 - lado)
        p.drawText(QRectF(x, r.y() + 25, largura, 18), Qt.AlignmentFlag.AlignVCenter,
                   fm.elidedText(str(caminho.parent), Qt.TextElideMode.ElideMiddle, largura))
        fonte.setPixelSize(14)
        fonte.setWeight(QFont.Weight.DemiBold)
        p.setFont(fonte)
        p.setPen(QColor(visual.tom("#26324a")))
        p.drawText(QRectF(x, r.y() + 5, largura, 20), Qt.AlignmentFlag.AlignVCenter,
                   p.fontMetrics().elidedText(caminho.name or str(caminho), Qt.TextElideMode.ElideMiddle, largura))
        p.restore()


class ListaArquivos(QListWidget):
    """Aceita arquivos arrastados do Windows. Vazia, vira a área de soltar, que também é clicável."""
    soltos = Signal(list)
    escolher = Signal()

    def __init__(self, titulo, dica):
        super().__init__()
        self.titulo, self.dica, self.sobrevoo = titulo, dica, False
        self.setAcceptDrops(True)
        self.setMouseTracking(True)
        self.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        self.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setItemDelegate(Linha(self))
        self.setAccessibleName(titulo)

    def _sobre(self, v):
        self.sobrevoo = v
        self.viewport().update()

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
            self._sobre(True)

    def dragMoveEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dragLeaveEvent(self, e):
        self._sobre(False)

    def dropEvent(self, e):
        self._sobre(False)
        e.acceptProposedAction()
        self.soltos.emit([u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()])

    def mouseReleaseEvent(self, e):
        super().mouseReleaseEvent(e)
        if not self.count() and e.button() == Qt.MouseButton.LeftButton:
            self.escolher.emit()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Delete:
            self.tirar()
        else:
            super().keyPressEvent(e)

    def tirar(self):
        for i in self.selectedItems():
            self.takeItem(self.row(i))

    def paintEvent(self, e):
        super().paintEvent(e)
        self.viewport().setCursor(Qt.CursorShape.ArrowCursor if self.count() else Qt.CursorShape.PointingHandCursor)
        if self.count() and not self.sobrevoo:
            return
        p = QPainter(self.viewport())
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        area = QRectF(self.viewport().rect()).adjusted(5, 5, -5, -5)
        p.setPen(QPen(QColor(visual.tom("#1d5fd1" if self.sobrevoo else "#b3bdcc")), 1.6, Qt.PenStyle.DashLine))
        fundo = QColor(visual.tom("#dbe7fb"))
        fundo.setAlpha(150)
        p.setBrush(fundo if self.sobrevoo else Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(area, 9, 9)
        if self.count():
            return
        alto = area.height() > 150
        y = area.center().y() - (52 if alto else 22)
        if alto:
            visual.icone("soltar", visual.AZUL).paint(p, int(area.center().x()) - 22, int(y) - 6, 44, 44)
            y += 48
        for texto, cor, tam, peso in ((self.titulo, "#26324a", 16, QFont.Weight.DemiBold),
                                      (self.dica, "#6b778d", 13, QFont.Weight.Normal)):
            f = QFont(self.font())
            f.setPixelSize(tam)
            f.setWeight(peso)
            p.setFont(f)
            p.setPen(QColor(visual.tom(cor)))
            p.drawText(QRectF(area.x() + 12, y, area.width() - 24, 24), Qt.AlignmentFlag.AlignCenter, texto)
            y += 25


class Sobre(QDialog):
    def __init__(self, pai):
        super().__init__(pai)
        self.setWindowTitle("Sobre o JustiPac")
        self.setFixedWidth(400)
        v = QVBoxLayout(self)
        v.setContentsMargins(28, 26, 28, 20)
        v.setSpacing(6)
        marca = QLabel()
        marca.setPixmap(QIcon(str(visual.LOGO)).pixmap(QSize(84, 84)))
        v.addWidget(marca, 0, Qt.AlignmentFlag.AlignHCenter)
        for texto, nome in (("JustiPac", "sobre_nome"), ("Versão " + versao.NOME_VERSAO, "fraco"),
                            ("Compactador de ZIP e RAR", ""), ("Rodrigo Niehues Chagas", "sobre_autor"),
                            ('<a href="https://rodsoft.com.br" style="color:#3f82f0">rodsoft.com.br</a>', ""),
                            ("Feito com Python e Qt. Abre RAR com o UnRAR, de Alexander Roshal.", "fraco")):
            r = QLabel(texto)
            r.setObjectName(nome)
            r.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            r.setWordWrap(True)
            r.setOpenExternalLinks(True)
            v.addWidget(r)
        v.addSpacing(8)
        fechar = QPushButton("Fechar")
        fechar.clicked.connect(self.accept)
        fechar.setDefault(True)
        botoes = [fechar]
        if atualizar := getattr(QApplication.instance(), "atualizar", None):
            procurar = QPushButton("Procurar atualização")
            procurar.clicked.connect(lambda: (self.accept(), atualizar.procurar()))
            botoes.insert(0, procurar)
        v.addLayout(linha(None, *botoes, None))


def rotulo(texto, nome="rotulo"):
    r = QLabel(texto)
    r.setObjectName(nome)
    return r


def linha(*itens, espaco=8):
    """None empurra o que vem depois para a direita."""
    h = QHBoxLayout()
    h.setSpacing(espaco)
    for i in itens:
        if i is None:
            h.addStretch(1)
        elif isinstance(i, tuple):
            h.addWidget(i[0], i[1])
        else:
            h.addWidget(i)
    return h


def campo(texto, *itens):
    v = QVBoxLayout()
    v.setSpacing(5)
    v.addWidget(rotulo(texto))
    v.addLayout(linha(*itens, espaco=6))
    return v


class Janela(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("JustiPac")
        self.resize(860, 680)
        self.setMinimumSize(700, 560)
        self.tarefa = None
        self.icones = QFileIconProvider()
        self.desenhados = []                       # (botão, desenho, cor), refeitos na troca de tema
        self.pilha = QStackedWidget()
        self.pilha.addWidget(self._aba_compactar())
        self.pilha.addWidget(self._aba_extrair())
        corpo = QWidget()
        corpo.setObjectName("corpo")
        v = QVBoxLayout(corpo)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        v.addWidget(self._topo())
        v.addWidget(self.pilha, 1)
        v.addWidget(self._rodape())
        self.setCentralWidget(corpo)
        self.redesenhar()
        self.mostrar_aba(0)

    # ------------------------------------------------------------ montagem

    def _botao(self, texto, acao, nome="", desenho=None, cor=visual.TINTA):
        b = QPushButton(" " + texto if desenho else texto)   # respiro entre o ícone e o nome
        b.setObjectName(nome)
        b.clicked.connect(lambda: acao())
        if desenho:
            b.setIconSize(QSize(18, 18))
            self.desenhados.append((b, desenho, cor))
        return b

    def redesenhar(self):
        for b, desenho, cor in self.desenhados:
            b.setIcon(visual.icone(desenho, cor))

    def _topo(self):
        topo = QFrame()
        topo.setObjectName("topo")
        h = QHBoxLayout(topo)
        h.setContentsMargins(16, 0, 14, 0)
        h.setSpacing(4)
        marca = QLabel()
        marca.setPixmap(QIcon(str(visual.LOGO)).pixmap(QSize(32, 32)))
        h.addWidget(marca)
        h.addSpacing(4)
        h.addWidget(rotulo("JustiPac", "marca"))
        h.addSpacing(18)
        self.grupo = QButtonGroup(self)
        for n, nome in enumerate(("Compactar", "Descompactar")):
            b = QToolButton()
            b.setObjectName("aba")
            b.setText(nome)
            b.setCheckable(True)
            self.grupo.addButton(b, n)
            h.addWidget(b)
        self.grupo.idToggled.connect(lambda n, ligado: ligado and self.pilha.setCurrentIndex(n))
        h.addStretch(1)
        sobre = QToolButton()
        sobre.setToolTip("Sobre o JustiPac")
        sobre.setAccessibleName("Sobre")
        sobre.setIconSize(QSize(20, 20))
        sobre.clicked.connect(lambda: Sobre(self).exec())
        self.desenhados.append((sobre, "sobre", visual.TINTA))
        self.chave = visual.ChaveTema(visual.ESCURO)
        self.chave.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.chave.setAccessibleName("Tema escuro")
        self.chave.toggled.connect(trocar_tema)
        h.addWidget(sobre)
        h.addSpacing(6)
        h.addWidget(self.chave)
        return topo

    def _rodape(self):
        self.rodape = QFrame()
        self.rodape.setObjectName("rodape")
        v = QVBoxLayout(self.rodape)
        v.setContentsMargins(18, 10, 18, 10)
        self.situacao = QLabel()
        self.situacao.setTextFormat(Qt.TextFormat.PlainText)
        self.situacao.setMinimumWidth(80)
        self.situacao.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.barra = QProgressBar(textVisible=False)
        self.btn_cancelar = self._botao("Cancelar", self._cancelar)
        self.btn_abrir = self._botao("Abrir pasta", self._abrir_resultado, desenho="abrir")
        v.addLayout(linha((self.situacao, 1), self.btn_abrir, self.btn_cancelar))
        v.addWidget(self.barra)
        self.rodape.hide()
        return self.rodape

    def _pagina(self):
        aba = QWidget()
        v = QVBoxLayout(aba)
        v.setContentsMargins(18, 16, 18, 16)
        v.setSpacing(12)
        return aba, v

    def _ficha(self):
        f = QFrame()
        f.setObjectName("ficha")
        v = QVBoxLayout(f)
        v.setContentsMargins(16, 12, 16, 14)
        v.setSpacing(12)
        return f, v

    def _campo_senha(self, dica):
        c = QLineEdit(placeholderText=dica, echoMode=QLineEdit.EchoMode.Password)
        ver = QToolButton()
        ver.setCheckable(True)
        ver.setToolTip("Mostrar a senha")
        ver.setAccessibleName("Mostrar a senha")
        ver.setIconSize(QSize(20, 20))
        ver.toggled.connect(lambda on: c.setEchoMode(QLineEdit.EchoMode.Normal if on else QLineEdit.EchoMode.Password))
        self.desenhados.append((ver, "ver", visual.TINTA))
        return c, ver

    def _aba_compactar(self):
        aba, v = self._pagina()
        self.entrada = ListaArquivos("Arraste arquivos e pastas para cá", "ou clique para escolher os arquivos")
        self.entrada.soltos.connect(self.adicionar)
        self.entrada.escolher.connect(self._escolher_arquivos)
        v.addWidget(self.entrada, 1)
        v.addLayout(linha(self._botao("Adicionar arquivos", self._escolher_arquivos, desenho="arquivo"),
                          self._botao("Adicionar pasta", self._escolher_pasta, desenho="pasta"), None,
                          self._botao("Remover", self.entrada.tirar, "leve", "remover"),
                          self._botao("Limpar", self.entrada.clear, "leve", "limpar")))
        ficha, f = self._ficha()
        self.formatos = QButtonGroup(self)
        botoes = []
        for n, ext in enumerate(("zip", "rar")):
            b = QPushButton(" " + ext.upper())
            b.setObjectName("formato")
            b.setCheckable(True)
            b.setIcon(QIcon(str(visual.PASTA / "icones" / (ext + ".ico"))))
            b.setIconSize(QSize(24, 24))
            self.formatos.addButton(b, n)
            botoes.append(b)
        botoes[0].setChecked(True)
        self.nivel = QComboBox()
        self.nivel.addItems(motor.NIVEIS)
        self.nivel.setCurrentText("Normal")
        self.nivel.setMinimumWidth(110)
        self.senha_c, ver = self._campo_senha("Opcional")
        h = QHBoxLayout()
        h.setSpacing(20)
        h.addLayout(campo("Formato", *botoes))
        h.addLayout(campo("Compressão", self.nivel))
        h.addLayout(campo("Senha", (self.senha_c, 1), ver), 1)
        f.addLayout(h)
        if not motor.pode_criar_rar():
            botoes[1].setEnabled(False)
            f.addWidget(rotulo("Para criar RAR é preciso ter o WinRAR instalado. Abrir RAR funciona sem ele."))
        v.addWidget(ficha)
        v.addLayout(linha(None, self._botao("Compactar", self.compactar, "principal")))
        return aba

    def _aba_extrair(self):
        aba, v = self._pagina()
        self.pacotes = ListaArquivos("Arraste arquivos ZIP ou RAR para cá", "ou clique para escolher")
        self.pacotes.setFixedHeight(126)
        self.pacotes.soltos.connect(self.adicionar_pacotes)
        self.pacotes.escolher.connect(self._escolher_pacotes)
        self.pacotes.currentItemChanged.connect(lambda *_: self._mostrar_conteudo())
        v.addWidget(self.pacotes)
        v.addLayout(linha(self._botao("Adicionar ZIP ou RAR", self._escolher_pacotes, desenho="arquivo"), None,
                          self._botao("Remover", self.pacotes.tirar, "leve", "remover"),
                          self._botao("Limpar", self.pacotes.clear, "leve", "limpar")))
        self.conteudo = QTreeWidget()
        self.conteudo.setHeaderLabels(["Conteúdo", "Tamanho", "Modificado em"])
        self.conteudo.setRootIsDecorated(False)
        self.conteudo.setUniformRowHeights(True)
        cab = self.conteudo.header()
        cab.setStretchLastSection(False)
        cab.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        cab.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.conteudo.setColumnWidth(1, 100)
        self.conteudo.setColumnWidth(2, 150)
        v.addWidget(self.conteudo, 1)
        ficha, f = self._ficha()
        self.destino = QLineEdit(placeholderText="Na mesma pasta do arquivo")
        self.destino.setClearButtonEnabled(True)
        self.senha_e, ver = self._campo_senha("Só se o arquivo tiver")
        self.senha_e.returnPressed.connect(self._mostrar_conteudo)
        h = QHBoxLayout()
        h.setSpacing(20)
        h.addLayout(campo("Extrair em", (self.destino, 1), self._botao("Escolher", self._escolher_destino)), 3)
        h.addLayout(campo("Senha", (self.senha_e, 1), ver), 2)
        f.addLayout(h)
        v.addWidget(ficha)
        v.addLayout(linha(None, self._botao("Descompactar", self.extrair, "principal")))
        return aba

    def mostrar_aba(self, n):
        self.grupo.button(n).setChecked(True)

    # ------------------------------------------------------------ listas

    def _incluir(self, lista, caminhos):
        atuais = {lista.item(i).data(Qt.UserRole).lower() for i in range(lista.count())}
        for c in caminhos:
            c = os.path.abspath(c)
            if c.lower() not in atuais and os.path.exists(c):
                tipo = Path(c).suffix.lower()[1:] if os.path.isfile(c) else ""
                item = QListWidgetItem(QIcon(str(visual.PASTA / "icones" / (tipo + ".ico"))) if tipo in ("zip", "rar")
                                       else self.icones.icon(QFileInfo(c)), "")
                item.setData(Qt.UserRole, c)
                item.setData(Qt.UserRole + 1, "Pasta" if os.path.isdir(c) else motor.tamanho_legivel(os.path.getsize(c)))
                item.setToolTip(c)
                lista.addItem(item)
                atuais.add(c.lower())

    def _caminhos(self, lista):
        return [lista.item(i).data(Qt.UserRole) for i in range(lista.count())]

    def adicionar(self, caminhos):
        self._incluir(self.entrada, caminhos)

    def adicionar_pacotes(self, caminhos):
        validos, recusados = [], []
        for c in caminhos:
            try:
                ok = os.path.isfile(c) and motor.tipo_do_arquivo(c)
            except motor.Erro:
                ok = False
            (validos if ok else recusados).append(c)
        self._incluir(self.pacotes, validos)
        if validos:
            self.pacotes.setCurrentRow(self.pacotes.count() - 1)
        if recusados:
            QMessageBox.warning(self, "JustiPac", "Não são arquivos ZIP ou RAR válidos:\n\n"
                                + "\n".join(Path(c).name for c in recusados[:10]))

    def _escolher_arquivos(self):
        self.adicionar(QFileDialog.getOpenFileNames(self, "Adicionar arquivos")[0])

    def _escolher_pasta(self):
        if p := QFileDialog.getExistingDirectory(self, "Adicionar pasta"):
            self.adicionar([p])

    def _escolher_pacotes(self):
        nomes = QFileDialog.getOpenFileNames(self, "Adicionar ZIP ou RAR", "",
                                             "Compactados (*.zip *.rar);;Todos (*)")[0]
        if nomes:
            self.adicionar_pacotes(nomes)

    def _escolher_destino(self):
        if p := QFileDialog.getExistingDirectory(self, "Extrair em"):
            self.destino.setText(os.path.normpath(p))

    def _mostrar_conteudo(self):
        self.conteudo.clear()
        atual = self.pacotes.currentItem()
        if not atual:
            return
        try:
            itens = motor.listar(atual.data(Qt.UserRole), self.senha_e.text())
        except motor.SenhaNecessaria:
            self._aviso_conteudo("Conteúdo protegido. Digite a senha e tecle Enter para ver.")
            return
        except motor.Erro as e:
            self._aviso_conteudo(str(e))
            return
        limite = 5000
        self.conteudo.addTopLevelItems([
            QTreeWidgetItem([i.nome, "" if i.pasta else motor.tamanho_legivel(i.tamanho),
                             i.data.strftime("%d/%m/%Y %H:%M") if i.data else ""]) for i in itens[:limite]])
        if len(itens) > limite:
            self._aviso_conteudo(f"... e mais {len(itens) - limite} itens")

    def _aviso_conteudo(self, texto):
        self.conteudo.addTopLevelItem(QTreeWidgetItem([texto]))

    # ------------------------------------------------------------ ações

    def compactar(self):
        origens = self._caminhos(self.entrada)
        if not origens:
            QMessageBox.information(self, "JustiPac", "Adicione pelo menos um arquivo ou pasta.")
            return
        senha = self.senha_c.text()
        if senha and self.senha_c.echoMode() == QLineEdit.Password:
            de_novo, ok = QInputDialog.getText(self, "Confirmar senha", "Digite a senha de novo:", QLineEdit.Password)
            if not ok:
                return
            if de_novo != senha:
                QMessageBox.warning(self, "JustiPac", "As senhas não são iguais.")
                return
        ext, nivel = ("zip", "rar")[self.formatos.checkedId()], self.nivel.currentText()
        primeira = Path(origens[0])
        base = primeira.name if primeira.is_dir() else primeira.stem
        sugestao = str(primeira.parent / f"{base}.{ext}")
        destino, _ = QFileDialog.getSaveFileName(self, "Salvar como", sugestao, f"{ext.upper()} (*.{ext})")
        if not destino:
            return
        if not destino.lower().endswith("." + ext):
            destino += "." + ext
            if os.path.exists(destino) and QMessageBox.question(
                    self, "JustiPac", f"{Path(destino).name} já existe. Substituir?") != QMessageBox.Yes:
                return

        def pronto(caminho):
            self.resultado = caminho.parent
            self._terminar(f"Criado: {caminho.name} ({motor.tamanho_legivel(caminho.stat().st_size)})", True)
        self._iniciar(lambda c: motor.compactar(origens, destino, nivel, senha, c), pronto)

    def extrair(self):
        pacotes = self._caminhos(self.pacotes)
        if not pacotes:
            QMessageBox.information(self, "JustiPac", "Adicione um arquivo ZIP ou RAR.")
            return
        destino, senha = self.destino.text().strip(), self.senha_e.text()

        def trabalho(controle):
            prontos, ignorados, erros = [], [], []
            for p in pacotes:
                controle.verificar()
                try:
                    pasta, atalhos = motor.extrair(p, destino or Path(p).parent, senha, controle)
                    prontos.append(pasta)
                    ignorados += atalhos
                except motor.Erro as e:
                    if len(pacotes) == 1:
                        raise
                    erros.append(f"{Path(p).name}: {e}")
            return prontos, ignorados, erros

        def pronto(r):
            prontos, ignorados, erros = r
            if prontos:
                self.resultado = prontos[0] if len(prontos) == 1 else prontos[0].parent
            texto = (f"Extraído em: {prontos[0].name}" if len(prontos) == 1
                     else f"{len(prontos)} de {len(pacotes)} arquivos extraídos")
            self._terminar(texto, bool(prontos))
            if erros:
                QMessageBox.warning(self, "JustiPac", "Não foi possível extrair:\n\n" + "\n".join(erros))
            if ignorados:
                QMessageBox.warning(self, "JustiPac", "Estes itens são atalhos ou referências internas e não "
                                    "foram extraídos:\n\n" + "\n".join(ignorados[:15]))
        self._iniciar(trabalho, pronto)

    # ------------------------------------------------------------ andamento

    def _iniciar(self, funcao, ao_concluir):
        self.pilha.setEnabled(False)
        self.rodape.show()
        self.btn_abrir.hide()
        self.btn_cancelar.setEnabled(True)
        self.btn_cancelar.show()
        self.barra.setValue(0)
        self.barra.show()
        self.situacao.setText("Trabalhando...")
        t = self.tarefa = Tarefa(funcao, self)
        t.progresso.connect(self._progresso)
        t.concluida.connect(ao_concluir)
        t.falhou.connect(self._falhou)
        t.cancelada.connect(lambda: self._terminar("Cancelado. O que estava em andamento foi descartado."))
        t.start()

    def _progresso(self, pct, texto):
        self.barra.setValue(pct)
        largura = max(80, self.situacao.width() - 50)
        self.situacao.setText(f"{pct}%  " + self.fontMetrics().elidedText(texto, Qt.ElideMiddle, largura))

    def _terminar(self, texto, com_resultado=False):
        self.pilha.setEnabled(True)
        self.barra.hide()
        self.btn_cancelar.hide()
        self.btn_abrir.setVisible(com_resultado)
        self.situacao.setText(texto)

    def _falhou(self, mensagem, senha):
        self._terminar("Não concluído.")
        QMessageBox.warning(self, "JustiPac", mensagem)
        if senha:
            self.senha_e.setFocus()
            self.senha_e.selectAll()

    def _cancelar(self):
        self.btn_cancelar.setEnabled(False)
        self.situacao.setText("Cancelando...")
        self.tarefa.controle.cancelar()

    def _abrir_resultado(self):
        if self.resultado.is_dir():
            os.startfile(self.resultado)

    def closeEvent(self, e):
        if self.tarefa and self.tarefa.isRunning():
            if QMessageBox.question(self, "JustiPac", "Há uma operação em andamento. Cancelar e sair?") != QMessageBox.Yes:
                e.ignore()
                return
            self.tarefa.controle.cancelar()
            self.tarefa.wait()
        e.accept()


def aplicar_tema(escuro):
    visual.ESCURO = bool(escuro)
    QApplication.styleHints().setColorScheme(Qt.ColorScheme.Dark if escuro else Qt.ColorScheme.Light)
    QApplication.instance().setStyleSheet(visual.folha_de_estilo())
    for j in QApplication.topLevelWidgets():
        if isinstance(j, Janela):
            j.redesenhar()
            j.chave.setChecked(visual.ESCURO)      # as outras janelas abertas acompanham


def trocar_tema(escuro):
    if escuro != visual.ESCURO:
        aplicar_tema(escuro)
        preferencias.mudar(tema="escuro" if escuro else "claro")


def preparar(argumentos):
    app = QApplication.instance() or QApplication(argumentos)
    app.setStyle("Fusion")
    app.setApplicationName("JustiPac")
    app.setWindowIcon(QIcon(str(visual.PASTA / "icones" / "justipac.ico")))
    app.tradutor = QTranslator()                   # botões Sim, Não e Cancelar em português
    if app.tradutor.load("qtbase_pt_BR", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
        app.installTranslator(app.tradutor)
    aplicar_tema(preferencias.ler().get("tema") == "escuro")
    return app


class Central(QObject):
    """Recebe os pedidos do menu do Windows.

    Com vários itens selecionados, o Windows abre o programa uma vez para cada um. Os
    pedidos que chegam juntos vão para a mesma janela, os demais abrem outra janela.
    """
    INTERVALO = 3.0

    def __init__(self, canal):
        super().__init__()
        self.janelas = []
        self.ultima = None
        self.modo = None
        self.quando = 0.0
        self.servidor = QLocalServer(self)
        self.servidor.setSocketOptions(QLocalServer.UserAccessOption)
        self.servidor.newConnection.connect(self._conexao)
        self.servidor.listen(canal)

    def _conexao(self):
        while s := self.servidor.nextPendingConnection():
            s.disconnected.connect(lambda s=s: self._recebido(s))
            if s.state() == QLocalSocket.UnconnectedState:
                self._recebido(s)

    def _recebido(self, s):
        dados = bytes(s.readAll())
        s.deleteLater()
        if dados:
            self.abrir(*json.loads(dados))

    def abrir(self, modo, caminhos):
        agora = time.monotonic()
        j = self.ultima
        junta = (caminhos and j and j.isVisible() and modo == self.modo and agora - self.quando < self.INTERVALO
                 and not (j.tarefa and j.tarefa.isRunning()))
        if not junta:
            self.janelas = [w for w in self.janelas if w.isVisible()]
            j = Janela()
            self.janelas.append(j)
            j.show()
        self.ultima, self.modo, self.quando = j, modo, agora
        if modo == "extrair":
            j.mostrar_aba(1)
            j.adicionar_pacotes(caminhos)
        else:
            j.adicionar(caminhos)
        j.raise_()
        j.activateWindow()


def enviar(canal, pedido):
    s = QLocalSocket()
    s.connectToServer(canal)
    if not s.waitForConnected(500):
        return False
    ctypes.windll.user32.AllowSetForegroundWindow(-1)  # deixa a janela já aberta vir para a frente
    s.write(json.dumps(pedido).encode("utf-8"))
    s.waitForBytesWritten(2000)
    s.disconnectFromServer()
    return s.state() == QLocalSocket.UnconnectedState or s.waitForDisconnected(2000)


def main():
    args = sys.argv[1:]
    if args[:1] == ["--autoteste"]:
        import autoteste
        return autoteste.rodar(args[1])
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Niehues.JustiPac")
    app = QApplication(sys.argv)
    caminhos = [os.path.abspath(c) for c in args if not c.startswith("--") and os.path.exists(c)]
    if "--extrair" in args:
        modo = "extrair"
    elif "--compactar" in args or not caminhos:
        modo = "compactar"
    else:
        modo = "extrair" if all(c.lower().endswith((".zip", ".rar")) for c in caminhos) else "compactar"

    canal = "JustiPac-" + os.environ.get("USERNAME", "usuario")
    trava = QLockFile(QDir(QDir.tempPath()).filePath(canal + ".lock"))
    trava.setStaleLockTime(0)
    limite = time.monotonic() + 10
    while not trava.tryLock(0):
        if enviar(canal, [modo, caminhos]):
            return 0
        if time.monotonic() > limite:
            break  # Melhor abrir uma janela separada do que não abrir nada.
        time.sleep(0.1)

    preparar(sys.argv)
    central = Central(canal)
    app.atualizar = telas_atualizar.Atualizar(lambda: [j for j in central.janelas if j.isVisible()])
    app.atualizar.ligar()
    central.abrir(modo, caminhos)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
