# JustiPac

Compacta e descompacta ZIP e RAR no Windows 10 e 11. Em português, com tema claro e escuro.

**Baixar:** [JustiPac-Windows-Setup.exe](https://github.com/nihause/Justipac/releases/latest/download/JustiPac-Windows-Setup.exe)
ou pela página de [downloads da RODSOFT](https://rodsoft.com.br/downloads.php#justipac). Não pede senha de administrador.

- Abre ZIP e RAR, com senha e divididos em partes, sem precisar do WinRAR
- Cria ZIP. Cria RAR quando o WinRAR está instalado, porque o formato é proprietário
- Senha com criptografia AES-256
- Menu do botão direito em pastas e arquivos
- Extrai sempre em pasta nova e recusa arquivo que tente gravar fora dela
- Procura versão nova no GitHub e só atualiza com a sua confirmação

ZIP com senha não abre no Explorador do Windows, só no JustiPac, no WinRAR ou no 7-Zip.

## Código

Python com PySide6. `pip install -r requirements.txt` e `python justipac.py`.

- `justipac.py`: janela, Sobre e janela única para vários itens do menu do Windows
- `motor.py`: compactar, listar e extrair, sem tela. O UnRAR só devolve bytes, quem grava em disco é o motor
- `visual.py`: paleta, ícones e chave de tema
- `atualizador.py` e `telas_atualizar.py`: atualização pelas Releases
- `unrar/`: UnRAR oficial de rarlab.com. **Manter atualizado**
- `testes/test_motor.py` e `autoteste.py` (`JustiPac --autoteste resultado.txt`)
- `ferramentas/empacotar.py`: gera `pacotes/JustiPac-Windows-Setup.exe`. Precisa do Inno Setup 6

Para publicar: mude `versao.py`, empacote e crie a Release com a etiqueta `v<VERSAO>-d<DIST>`, levando o instalador
e o `SHA256SUMS.txt`.

Licenças dos componentes em `LICENCAS.txt`.
