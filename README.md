# Letraria

Jogo educacional de letramento, em português do Brasil, para computador e TV Box. O Léo atravessa cinco mundos, das vogais às frases. Funciona offline: a internet só é usada para consultar e baixar uma versão nova.

O nome, o subtítulo e a série ficam em `config.py`. O número da versão fica no arquivo `VERSION`, na raiz.

## Começar

No Windows, com Python 3.12 instalado:

```powershell
.\run.bat
```

Na primeira vez o `run.bat` cria o ambiente e instala `pygame-ce`, `numpy` e `edge-tts`. Nas seguintes, o jogo abre direto.

No Linux:

```bash
./run.sh
```

Comandos úteis, a partir da pasta do jogo:

```powershell
.\.venv\Scripts\python.exe main.py --check
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe main.py --diagnose
```

`LETRARIA_SEED=42` repete a mesma sequência de desafios. `LETRARIA_DATA_DIR` escolhe a pasta dos saves, útil em testes.

## O que o jogador encontra

Cinco mundos, dez fases em cada um. A próxima fase abre quando a anterior é concluída. As anteriores podem ser repetidas.

| Mundo | Nome | O que se pratica |
| --- | --- | --- |
| 1 | Floresta das Vogais | Vogais |
| 2 | Mar das Consoantes | Consoantes |
| 3 | Montanhas das Sílabas | Sílabas |
| 4 | Deserto das Palavras | Palavras |
| 5 | Galáxia das Frases | Frases |

O menu tem continuar, nova aventura, mapa, progresso, ajustes e saída. Nova aventura começa com o perfil Jogador, sem pedir apelido. A narração está em português do Brasil. O progresso fica em SQLite, fora da pasta do jogo: `%LOCALAPPDATA%\letraria` no Windows e `~/.local/share/letraria` no Linux. Não há conta, e-mail nem diagnóstico clínico.

Dentro de uma fase, no teclado: setas para mover, Enter para confirmar, Z para correr, X para o Léo cumprimentar, C para ouvir o objetivo, V para a dica. F10 alterna o conforto sensorial e F11 a tela cheia. Controle USB usa o mesmo mapa de um joystick PlayStation.

## Publicar uma versão

O envio para o GitHub e o aumento do `VERSION` ficam no `publicar.bat`. O passo a passo, inclusive o login pelo navegador, está em `GITHUB.md`.

```powershell
.\publicar.bat --correcao "o que foi corrigido"
.\publicar.bat --conteudo "o que entrou de novo"
.\publicar.bat --grande "a mudança grande"
```

Rodar `publicar.bat` sem um desses modos não publica e não muda o número.

## TV Box

A instalação no Armbian está em `docs/INSTALL_ARMBIAN.md`. Com internet, o jogo lê o `VERSION` do GitHub. Se o número de lá for maior, o Léo pergunta se a criança quer atualizar. Só então o aparelho baixa o repositório e troca os arquivos do jogo. O progresso da criança não entra nesse pacote.

## Onde ler mais

- `GITHUB.md` — publicação e atualização automática
- `FASES.md` — o que cada tipo de fase ensina
- `docs/ARCHITECTURE.md` — arquitetura
- `docs/CONTROLS.md` — controles
