<p align="center">
  <img src="docs/imagens/abertura.png" alt="Abertura do Letraria, com o Léo e a frase As aventuras de Léo pelos mundos" width="860">
</p>

<h1 align="center">Letraria</h1>

<p align="center">
  <strong>As aventuras de Léo pelos mundos</strong><br>
  Jogo educacional de letramento, em português do Brasil, feito para jogar offline no computador e na TV Box.
</p>

<p align="center">
  Instituto Federal da Paraíba · Projeto Unboxing · Receita Federal do Brasil
</p>

O **Letraria** foi criado no Instituto Federal da Paraíba para apoiar o letramento de pessoas com Transtorno do Espectro Autista (TEA), deficiência intelectual e outras necessidades educacionais específicas. O Léo atravessa cinco mundos, das vogais às frases. A atividade, a dificuldade e a ajuda se ajustam ao desempenho de cada pessoa. Nada disso depende da idade nem de um diagnóstico.

O jogo reconhece letras, trabalha a consciência fonológica, liga o som à letra, forma palavras e propõe leituras do dia a dia. A tela é clara, a voz acompanha o que se vê, o retorno é imediato e dá para jogar com teclado, mouse ou controle. Tudo funciona sem internet. A rede só entra na hora de procurar uma versão nova.

<p align="center">
  <img src="docs/imagens/menu.png" alt="Menu do Letraria, com Jogar, Progresso, Configurações, Sobre e Sair" width="860">
</p>

## A história

As letras sumiram dos mundos e foram parar na nave do Papaletras. O Léo sai para buscá-las: floresta, mar, montanhas, deserto e espaço. Cada mundo repete a mesma escada, com outro tema. São dez fases em cada um. A próxima abre quando a anterior termina, e as anteriores podem ser jogadas de novo.

<p align="center">
  <img src="docs/imagens/historia.png" alt="Narradora apresentando os cinco mundos cheios de letras" width="860">
</p>

| Mundo | Nome | O que se pratica |
| --- | --- | --- |
| 1 | Floresta das Vogais | Vogais |
| 2 | Mar das Consoantes | Consoantes |
| 3 | Montanhas das Sílabas | Sílabas |
| 4 | Deserto das Palavras | Palavras |
| 5 | Galáxia das Frases | Frases |

<p align="center">
  <img src="docs/imagens/mapa.png" alt="Mapa da Floresta das Vogais, com as dez fases" width="860">
</p>

<p align="center">
  <img src="docs/imagens/fase.png" alt="Fase Cestas da Clareira, levando a vogal até a cesta" width="430">
  <img src="docs/imagens/mar.png" alt="Fase Conchas das Consoantes, no fundo do mar" width="430">
</p>

## Como jogar

No menu há continuar, nova aventura, mapa, progresso, ajustes e saída. Uma aventura nova começa com o perfil Jogador, sem pedir apelido.

Dentro da fase, no teclado: setas para mover, Enter para confirmar, Z para correr, X para o Léo cumprimentar, C para ouvir o objetivo e V para a dica. F10 alterna o conforto sensorial e F11 a tela cheia. Um controle USB usa o mesmo mapa de um joystick PlayStation.

A narração está em português do Brasil. O progresso fica neste computador, em SQLite, fora da pasta do jogo: `%LOCALAPPDATA%\letraria` no Windows e `~/.local/share/letraria` no Linux. Não há conta, e-mail nem diagnóstico clínico.

## O projeto

**Desenvolvimento de uma plataforma de jogos adaptativos para letramento em TV Boxes descaracterizadas: tecnologia assistiva, inclusão educacional e economia circular.**

Projeto contemplado no Edital n° 21/2026 – PIBITI/CNPq.

A plataforma combina tecnologia assistiva, estratégias pedagógicas e adaptação ao desempenho. Um diferencial é o aparelho em que ela roda: TV Boxes apreendidas pela Receita Federal, descaracterizadas e recondicionadas pelo [Projeto Unboxing](https://www.instagram.com/unboxingifpb/) até virarem minicomputadores para a escola. O que ia ser descartado volta como instrumento de inclusão.

### Equipe

- Orientador: Gustavo de Araujo Sabry (gustavo.sabry@ifpb.edu.br)
- Discente bolsista: Emerson Sormany de Azevedo Costa
- Discente voluntário: Marcelo Alves de Oliveira

### Parceria

Instituto Federal da Paraíba (IFPB) e Receita Federal do Brasil (RFB), pelo Projeto Unboxing. Instagram: [@unboxingifpb](https://www.instagram.com/unboxingifpb/).

## Começar no computador

É preciso o Python 3.12. No Windows:

```powershell
.\run.bat
```

Na primeira vez o comando cria o ambiente e instala as bibliotecas. Nas seguintes, o jogo abre direto. No Linux, use `./run.sh`.

```powershell
.\.venv\Scripts\python.exe main.py --check
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

`LETRARIA_SEED=42` repete a mesma sequência de desafios. `LETRARIA_DATA_DIR` escolhe a pasta dos saves.

## Versão e TV Box

O número desta versão está no arquivo `VERSION`, na raiz. Para publicar uma correção, um conteúdo novo ou uma mudança grande, use o `publicar.bat`. O passo a passo está em [GITHUB.md](GITHUB.md).

Na TV Box, a instalação está em [docs/INSTALL_ARMBIAN.md](docs/INSTALL_ARMBIAN.md). Com internet, o jogo compara o `VERSION` local com o do GitHub. Se o de lá for maior, o Léo pergunta se a criança quer atualizar. O progresso dela não entra nesse pacote.

## Onde ler mais

- [GITHUB.md](GITHUB.md) — publicar e atualizar
- [FASES.md](FASES.md) — o que cada tipo de fase ensina
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — arquitetura
- [docs/CONTROLS.md](docs/CONTROLS.md) — controles
- [desenvolvedores.md](desenvolvedores.md) — o texto da tela Sobre
