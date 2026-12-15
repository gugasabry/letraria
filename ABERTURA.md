# Abertura ao iniciar o jogo — receita a partir do Cidadania Fiscal

Quando o executável do Cidadania Fiscal sobe, **antes do menu**, o jogador vê uma abertura animada: uma caixa se abre (o “unboxing”), o nome do jogo nasce letra a letra, e — só na primeira vez — uma barra prepara as vozes. Isso contextualiza o produto (Projeto Unboxing, TV Box, IFPB) sem um vídeo externo.

Este arquivo descreve o que foi feito, em que arquivos, e como repetir no Letraria (cartão do vale, Léo, título).

A introdução **depois de Nova partida** (diálogo de personagens) está em `INTRODUCAO.md`. São duas camadas diferentes:

| Camada | Quando | Função |
|--------|--------|--------|
| Abertura (`BootScene`) | Ao ligar o jogo | Marca, atmosfera, cache de voz |
| Título (`TitleScene`) | Em seguida | Menu sobre arte-chave, boas-vindas faladas uma vez |
| Prólogo (`StoryScene`) | Jogar / Nova partida | História e personagens |

---

## 1. Experiência completa ao “dar o play”

1. Tela cheia, mouse oculto, fade entre cenas (~0,22 s saindo / 0,28 s entrando).
2. **Boot (mínimo 2,6 s):** fundo em degradê escuro; logotipo da caixa que se abre; palavra UNBOXING revelada letra a letra; subtítulo CIDADANIA FISCAL; rodapé IFPB · Projeto Unboxing.
3. Se for a **primeira execução com narração ligada** e ainda faltarem MP3s: barra “Preparando a narração do jogo… N de M”, aviso de que é só a primeira vez, opção de pular com OK depois de 3 s (o restante segue em segundo plano).
4. Quando as falas **prioritárias** estão prontas (ou o jogador pulou, ou passaram 45 s): transição para o **título**.
5. Título: ilustração de capa em panorâmica, menu à esquerda, faixa institucional embaixo, música `aspire.mp3`. Na primeira visita à cena na sessão, a Box fala `ui_lines.welcome`: *“Bem-vindo ao Unboxing Cidadania Fiscal!”*

Nada disso é o prólogo da Vila Esperança. O prólogo só começa se o jogador escolher Jogar/Nova partida.

---

## 2. BootScene — a caixa que se abre

Arquivo: `src/unboxing/scenes/boot.py`.

### 2.1 Ideia

O nome Unboxing vira metáfora visível: uma **caixa de papelão (TV Box)** se abre e solta luz. É identidade do projeto (reuso de TV Boxes) e gancho emocional, não um logo estático.

### 2.2 Animação (`draw_box_logo`)

Desenho vetorial em pygame (sem sprite de caixa):

- Corpo retângulo verde IF (`config.IF_GREEN`).
- Duas tampas (polígonos) que **rotacionam para fora** com o parâmetro `opening` (0 → 1), uma vermelha de cada lado — cores institucionais IF.
- Com `opening` > 0: círculo de brilho e **7 raios** saindo da dobradiça (lime).
- Escala da caixa usa easing `out_back` nos primeiros 0,6 s (cresce passando um pouco do tamanho e volta — “pop”).
- `opening` usa `out_cubic((t - 0,6) / 0,7)`: a tampa só começa depois do pop.

### 2.3 Nome letra a letra

A partir de t = 0,9 s, a cada 0,07 s uma letra de `"UNBOXING"` aparece e sobe com `out_back` (30 px). O subtítulo “CIDADANIA FISCAL” entra depois de 1,6 s.

Isso imita vinheta de jogo, não um fade de texto único. Cada letra é um evento.

### 2.4 Primeira execução: preparar a voz

`BootScene.enter()`:

```python
narrator.prepare(self.game.content.lines())
self.first_run = narrator.total > 0 and narrator.enabled
```

`Narrator` (`engine/tts.py`):

- Lista todas as falas do JSON (prólogo, capítulos, UI).
- As do prólogo são **priority**.
- Gera MP3 com edge-tts (voz neural) em thread; cache em disco indexado por hash do texto + voz.
- Sem internet: SAPI / espeak-ng → WAV; se falhar, só legenda.
- `priority_ready()`: já pode ir ao menu quando as falas da abertura/prólogo existem, mesmo que o resto ainda baixe.

A barra só aparece se `first_run`. Depois, o boot é só a vinheta (2,6 s) e o crédito do IFPB.

Pular: OK ou VOLTAR depois de 3 s define `skip = True`. Teto: 45 s (`MAX_WAIT`), para a TV Box nunca ficar presa se a rede falhar.

### 2.5 Encadeamento

`game.py` começa na `BootScene`. Quando `time > MIN_TIME` e (`priority_ready` ou skip ou timeout) e não está em fade: `switch(TitleScene)`.

---

## 3. TitleScene — arte-chave contextualizada

Arquivo: `src/unboxing/scenes/title.py`.

### 3.1 Fundo

`gfx.Backdrop("keyart", darken=20, left_fade=240, bottom_fade=150)`:

- Ilustração de capa (`assets` / `keyart`), **maior que 1280×720**.
- Panorâmica senoidal lenta (`sin` no X e no Y) — a cidade parece viva.
- Escurece 20; **fade à esquerda** (240) para o texto/menu lerem sobre a arte; **fade embaixo** (150) para a faixa institucional.

A arte não é um wallpaper estático: é cenário. O menu “mora” no lado escurecido.

### 3.2 Hierarquia verbal (entrada em easing)

Com `out_cubic` nos primeiros 0,8 s, o bloco esquerdo desliza 60 px:

1. Pílula vermelha: `JOGO EDUCATIVO`
2. Título enorme: `UNBOXING` (sombra + extrabold branco)
3. Linha verde: `CIDADANIA FISCAL`
4. Subtítulo do JSON (`meta.subtitle`): *“Desembalando o caminho dos tributos”*
5. Menu (Continuar / Jogar ou Nova partida / Desafio / Opções / Sobre / Sair)

Continuar só aparece com progresso; o índice dos outros itens **não muda** (o Continuar fica oculto, não some da lista). Assim o jogador não “erra” o botão depois da primeira sessão.

### 3.3 Faixa institucional (78 px)

Barra branca inferior:

- Meia borda verde IF, meia vermelha IF.
- Esquerda: logo IFPB (PNG em `assets/brand/` se houver autorização) **ou** marca geométrica desenhada (10 blocos + círculo vermelho).
- “UMA INICIATIVA DO” + “Instituto Federal da Paraíba (IFPB) · Projeto Unboxing” + ícone e `@unboxingifpb`.
- Direita: “PARCERIA” + “Receita Federal do Brasil · Cidadania Fiscal” + logo RFB se existir.

Isso contextualiza **quem fez** e **com quem**, sem abrir um PDF. No Letraria, o equivalente seria faixa do IFPB / pesquisa / escola, se couber, ou simplesmente o nome do vale e o tom editorial.

### 3.4 Som e fala

- Música de cama: `aspire.mp3` (loop).
- Classe `TitleScene.welcomed`: na **primeira** `enter` da sessão, `game.say(content.ui["welcome"])`. Não repete cada vez que se volta do mapa.

### 3.5 Controles visíveis

Dica no rodapé: `▲▼ Escolher` · `OK Confirmar`. Sem parágrafo de tutorial.

---

## 4. Detalhes de produção que sustentam a abertura

- **Tela cheia** com `FULLSCREEN | SCALED` e vários fallbacks (`game.py` `_open_display`).
- **Cache gráfico** (`gfx.py`): textos, painéis e imagens “tratadas” não são recriados a cada quadro (TV Box 1 GB).
- **Conteúdo em JSON**: trocar o subtítulo ou o welcome não exige recompilar.
- **Pronúncia** (`meta.pronounce`): “IFPB” → “I F P B” na voz, para o sintetizador não engolir a sigla.

---

## 5. Como replicar no Letraria

O Letraria hoje abre em `LoadingScene` (só se faltar cache de voz) ou direto em `TitleScene` com cartão `letraria_cartao`, céu desenhado e a fala *“Olá! Eu sou o Léo…”*. Não há vinheta de marca nem panorâmica de keyart institucional.

### 5.1 Camada Boot (ao clicar o ícone)

Criar `scenes/boot_scene.py` (ou reaproveitar `loading_scene.py` e enriquecê-la):

1. Fundo em degradê do vale (céu já existe em `graphics/look.py`).
2. Símbolo animado do mundo: por exemplo a **letra A floral** crescendo (`out_back`) e um brilho (`opening`), em vez da caixa — ou o portal das vogais se abrindo.
3. Palavra **LETRARIA** letra a letra (mesmo ritmo 0,07 s).
4. Subtítulo **Vale das Descobertas**.
5. Se `should_prepare_voice()`: manter a barra atual da loading (“Preparando a voz da amiga”).
6. Mínimo ~2,5 s; depois `goto("title")`.

Não coloque diálogo longo no boot. O boot é **marca + espera da voz**. A história fica para o prólogo.

### 5.2 Camada Título

Já existe menu e cartão. Para chegar perto do Cidadania Fiscal:

- Usar o JPG/PNG de capa em panorâmica (`Backdrop` ou um blit com offset senoidal em `letraria_cartao`, que já é 1280×720 — para Ken Burns de verdade, exportar a arte um pouco maior, ~1400×800).
- Escurecer a faixa direita ou esquerda onde está o menu (o Letraria já desenha um véu 460×720 à direita do cartão).
- Uma linha de contexto sob o título (*“Um vale para ouvir, traçar e juntar letras”*), equivalente ao subtitle.
- Fala de boas-vindas **uma vez por sessão**, não a cada retorno (hoje `on_enter` do título fala sempre).
- Dicas de controle discretas no rodapé, não no meio da arte.

### 5.3 Música

O Cidadania Fiscal usa `aspire.mp3` no título. O Letraria já mapeia `title` → `banquet`. Manter uma cama só do título, volume baixo, e **cortar** ao entrar no prólogo ou no mapa (o Letraria já troca a trilha por cena).

### 5.4 Ordem sugerida no Letraria

```
Ícone da TV  →  Boot/vinheta (+ cache de voz)
             →  Título (keyart + menu + “bem-vindo” uma vez)
             →  [Nova aventura]  →  Prólogo dialogado (INTRODUCAO.md)
             →  Mapa do vale
             →  Fase 1 …
```

### 5.5 Critério de pronto

Em cinco segundos o jogador deve reconhecer: **nome do jogo**, **tom (acolhedor, infantil, vale)**, **que existe um guia**. Se a tela parecer um editor de fases, a abertura falhou. Se parecer um lugar, funcionou.

---

## 6. Arquivos de referência no Cidadania Fiscal

| Peça | Caminho |
|------|---------|
| Vinheta e caixa | `src/unboxing/scenes/boot.py` |
| Título, menu, faixa IFPB/RFB | `src/unboxing/scenes/title.py` |
| Fundo panorâmico e tratamento de arte | `src/unboxing/engine/gfx.py` (`Backdrop`, `treated`) |
| TTS e barra da primeira vez | `src/unboxing/engine/tts.py` |
| Laço, fade, `say` | `src/unboxing/game.py` |
| Welcome e subtítulo | `content/jogo.json` → `ui_lines.welcome`, `meta.subtitle` |
| Confirmação de nova partida | `src/unboxing/scenes/confirm.py` |

Use este arquivo para a **primeira impressão ao ligar**. Use `INTRODUCAO.md` para a **conversa após Nova aventura**. Use `FASES.md` para o que acontece **dentro** de cada fase e nos mundos seguintes.
