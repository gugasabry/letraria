# Letraria — Vale das Descobertas

Jogo educacional 2D, nativo e offline, para apoio ao letramento. O nome, o subtítulo e a série ficam em `config.py` (`GAME_TITLE`, `GAME_SUBTITLE`, `GAME_SERIES`).

A versão 1.0 traz o mundo **Vale das Descobertas**, com dez fases, mapa, progresso, adaptação de apoio, teclado, mouse e joystick USB. A arte e a música são geradas no próprio programa, para caber numa TV Box com pouco armazenamento.

## Começar no computador de desenvolvimento

Requisitos: Python 3.11 ou superior, `pygame-ce` e `numpy`.

```bash
py -3.12 -m pip install -r requirements.txt
py -3.12 main.py
```

No Windows também existe `run.bat`. No Linux, `./run.sh`.

Comandos úteis:

```bash
py -3.12 main.py --check
py -3.12 -m unittest discover -s tests -v
py -3.12 main.py --diagnose
py -3.12 tools/export_content.py
```

`LETRARIA_SEED=42` repete a mesma sequência de desafios. `LETRARIA_DATA_DIR` escolhe a pasta dos saves, útil em testes.

## O que o jogador encontra

- Continuar, nova aventura, mapa, progresso, ajustes e saída.
- Nova aventura começa direto, com o perfil Jogador, sem pedir apelido.
- Mapa com dez fases. A próxima abre quando a anterior é concluída. As anteriores podem ser repetidas.
- Cada fase tem uma música própria. A narração fica em português do Brasil.
- F9 abre o painel da pesquisa. F10 alterna o conforto sensorial. F11 alterna a tela cheia.

O progresso fica em SQLite, em `%LOCALAPPDATA%\letraria` no Windows e em `~/.local/share/letraria` no Linux. Não há conta, e-mail nem diagnóstico clínico.

## Fases do Vale

1. Portal das Vogais — levar a vogal até a cesta.
2. Ecos do Bosque — estourar a bolha com o mesmo som inicial.
3. Trilha das Letras — escolher a figura pela letra inicial.
4. Varinha das Letras — ligar os pontos do traçado.
5. Pontes do Vale — plataforma com pulo assistido e letras em ordem.
6. Oficina das Sílabas — juntar consoante e vogal.
7. Canto do Passarinho — uma batida para cada sílaba.
8. Trem das Sílabas — ordenar os vagões e atravessar.
9. Feira das Palavras — ler a placa, associar a figura e encontrar uma rima.
10. Portal do Leitor — frases e revisão conforme o desempenho.

A instalação na TV Box (SSH/SCP para `unboxing@192.168.0.110`) está em `docs/INSTALL_ARMBIAN.md`. A arquitetura está em `docs/ARCHITECTURE.md`.
