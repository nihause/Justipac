# -*- coding: utf-8 -*-
"""Procura versão nova ao abrir e a cada 6 horas. Só instala com o sim da pessoa."""
import time

from PySide6.QtCore import QObject, Qt, QThread, QTimer, Signal
from PySide6.QtWidgets import QApplication, QMessageBox, QProgressDialog

import atualizador
import preferencias
import versao

INTERVALO = 6 * 3600


class _Fio(QThread):
    andou = Signal(int)
    veio = Signal(object)
    errou = Signal(str)

    def __init__(self, funcao, pai):
        super().__init__(pai)
        self.funcao, self.desistir = funcao, False
        self.finished.connect(self.deleteLater)

    def _andou(self, feito, total):
        self.andou.emit(min(100, feito * 100 // total) if total else 0)
        return not self.desistir

    def run(self):
        try:
            self.veio.emit(self.funcao(self._andou))
        except atualizador.ErroAtualizacao as e:
            self.errou.emit(str(e))
        except Exception as e:                      # nunca deixar a busca presa em "ocupado"
            self.errou.emit("Não consegui procurar atualizações: %s" % e)


class Atualizar(QObject):
    def __init__(self, janelas):
        """janelas: função que devolve as janelas abertas."""
        super().__init__()
        self.janelas, self.ocupado, self.quieto, self.barra, self.fio = janelas, False, True, None, None
        self.relogio = QTimer(self)
        self.relogio.timeout.connect(self.sozinho)

    def ligar(self):
        if atualizador.CONGELADO:
            self.relogio.start(INTERVALO * 1000)
            QTimer.singleShot(4000, self.sozinho)

    def _janela(self):
        ativa = QApplication.activeWindow()
        return ativa if ativa is not None else next(iter(self.janelas()), None)

    def sozinho(self):
        if time.time() - float(preferencias.ler().get("procurou", 0)) >= INTERVALO:
            self.procurar(True)

    def procurar(self, quieto=False):
        if self.ocupado:
            return
        if not atualizador.CONGELADO:
            self._dizer("Esta cópia roda direto das fontes e não se atualiza sozinha.")
            return
        self.ocupado, self.quieto = True, quieto
        self._rodar(lambda _: atualizador.buscar(), self._achou)

    def _rodar(self, funcao, pronto):
        self.fio = _Fio(funcao, self)
        self.fio.veio.connect(pronto)
        self.fio.errou.connect(self._errou)
        self.fio.start()

    def _dizer(self, texto):
        QMessageBox.information(self._janela(), "JustiPac", texto)

    def _trabalhando(self):
        return any(j.tarefa and j.tarefa.isRunning() for j in self.janelas())

    def _achou(self, nova):
        self.ocupado = False
        if nova is not None and self.quieto and (QApplication.activeModalWidget() or self._trabalhando()):
            return                                  # não interrompe: fica para a próxima
        preferencias.mudar(procurou=time.time())
        if nova is not None:
            self.ocupado = True
            self._perguntar(nova)
        elif not self.quieto:
            self._dizer("Você já está na versão mais nova, a %s." % versao.NOME_VERSAO)

    def _errou(self, texto):
        self.ocupado = False
        self._fechar_barra()
        if texto and not self.quieto:
            QMessageBox.warning(self._janela(), "JustiPac", texto)

    def _fechar_barra(self):
        if self.barra is not None:
            self.barra.blockSignals(True)
            self.barra.close()
            self.barra.deleteLater()
            self.barra = None

    def _perguntar(self, nova):
        cx = QMessageBox(QMessageBox.Icon.Information, "JustiPac",
                         "Há uma versão nova, a %s. A sua é a %s." % (nova["versao"], versao.NOME_VERSAO), parent=self._janela())
        cx.setTextFormat(Qt.TextFormat.PlainText)
        cx.setInformativeText((nova["notas"][:900] + "\n\n" if nova["notas"] else "") +
                              "O programa fecha, atualiza e abre de novo.")
        sim = cx.addButton("Atualizar agora", QMessageBox.ButtonRole.AcceptRole)
        cx.addButton("Depois", QMessageBox.ButtonRole.RejectRole)
        cx.exec()
        if cx.clickedButton() is not sim:
            self.ocupado = False
            return
        self.quieto = False
        self.barra = barra = QProgressDialog("Baixando a versão %s..." % nova["versao"], "Cancelar", 0, 100, self._janela())
        barra.setWindowTitle("JustiPac")
        barra.setWindowModality(Qt.WindowModality.ApplicationModal)
        barra.setMinimumDuration(0)
        barra.setAutoClose(False)
        barra.setAutoReset(False)
        self._rodar(lambda andou: atualizador.baixar(nova, andou), self._instalar)
        self.fio.andou.connect(barra.setValue)
        barra.canceled.connect(lambda fio=self.fio: setattr(fio, "desistir", True))
        barra.show()

    def _instalar(self, pacote):
        self.ocupado = False
        self._fechar_barra()
        while self._trabalhando():
            r = QMessageBox.question(self._janela(), "JustiPac", "Ainda há arquivos sendo compactados ou extraídos. "
                                     "Espere terminar e clique em Repetir.",
                                     QMessageBox.StandardButton.Retry | QMessageBox.StandardButton.Cancel)
            if r != QMessageBox.StandardButton.Retry:
                return
        try:
            atualizador.aplicar(pacote)
        except OSError as e:
            QMessageBox.warning(self._janela(), "JustiPac", "Não consegui abrir o instalador: %s" % e)
            return
        QApplication.exit(0)
