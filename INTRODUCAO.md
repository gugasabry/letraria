# Introdução dialogada — receita a partir do Cidadania Fiscal

No projeto `C:\Users\guga_\OneDrive\Documentos\CidadaniaFiscal`, depois que a pessoa escolhe **Nova partida** (ou **Jogar** na primeira vez), o jogo **não joga ainda**. Personagens conversam em um prólogo ilustrado, com voz, até o mapa abrir. Isso aumenta o pertencimento: o jogador entra numa história, não numa lista de fases.

Este arquivo descreve essa abordagem com o detalhe necessário para replicá-la no Letraria (Léo, Lumi e o Vale das Descobertas).

---

## 1. O que o jogador vive hoje no Cidadania Fiscal

1. Tela inicial (já depois da abertura animada — ver `ABERTURA.md`).
2. Se **não há progresso**: o botão principal é **Jogar**. Ao confirmar, o prólogo começa na hora.
3. Se **já há progresso**: aparece **Continuar** e **Nova partida**. Nova partida abre um **pedido de confirmação** (perigoso, “Não” pré-selecionado): *“As estrelas, os recordes e os capítulos liberados serão apagados.”*
4. Confirmou: o save zera (`reset_progress`) e chama `play_prologue`.
5. Cinco painéis de diálogo, um a um, com imagem de fundo, voz e caixa de fala.
6. Ao terminar (ou ao pular com VOLTAR), grava `seen_prologue = true` e vai ao **mapa do mundo**.

Quem já viu o prólogo e aperta Continuar/Jogar **pula** a conversa e cai no mapa. Em Opções existe **Rever a abertura**, que dispara o mesmo prólogo sem apagar o save.

No Letraria de hoje, **Nova aventura** cria perfil e vai direto ao mapa; o Léo só fala uma frase na tela inicial. A introdução dialogada ainda não existe.

---

## 2. Por que isso aumenta a inserção

- **Contrato narrativo.** Antes da mecânica, o jogador entende *quem fala*, *onde está* e *qual é a missão*.
- **Personagem-guia.** A mascote Box se apresenta (era uma TV Box retida, ganhou missão educativa). No Letraria o equivalente é o Léo (e, se quiser, a Lumi).
- **Lugar fictício, mas concreto.** “Amanhece em Vila Esperança” ancora o cenário. No Letraria: o Vale das Descobertas.
- **Pergunta que o jogo vai responder.** “Mas quem paga por tudo isso?” No Letraria: “De onde vêm as letras? Como a boca faz o som? Como a palavra se junta?”
- **Convite à ação.** A última fala aponta o mapa: “Escolha o primeiro capítulo.” Sem tutorial de botões no meio da conversa.

Não é um cutscene longo: são **5 falas curtas**, avançadas no ritmo da criança (OK / A).

---

## 3. Conteúdo: o prólogo é dado, não código

Arquivo: `CidadaniaFiscal/content/jogo.json`, chave `prologue`.

Cada painel:

```json
{ "image": "story_city", "who": "narrador", "text": "Amanhece em Vila Esperança. …" }
```

Campos:

| Campo | Função |
|-------|--------|
| `image` | Fundo daquele passo (pode mudar a cada fala) |
| `who` | Falante: `narrador` ou `box` (define voz, cor da faixa e se o retrato aparece) |
| `text` | Legenda + texto sintetizado |

Prólogo atual (estrutura dramática a copiar):

1. **Narrador + lugar.** Amanhecer, escola, posto, rua — o mundo existe sem o jogador.
2. **Narrador + pergunta.** “Mas quem paga por tudo isso?” — conflito / curiosidade.
3. **Mascote se apresenta.** Origem da Box, tom afetivo e honesto.
4. **Mascote explica a missão.** O que o jogador vai descobrir.
5. **Convite.** “Vamos desembalar…? Escolha o primeiro capítulo no mapa!”

Vozes em `content.py`:

```python
VOICES = {"box": "pt-BR-FranciscaNeural", "narrador": "pt-BR-AntonioNeural"}
SPEAKER_NAMES = {"box": "BOX", "narrador": "NARRADOR"}
```

Duas vozes = duas identidades. No Letraria: por exemplo narrador (Francisca ou Antônio) + Léo (outra voz, ou a mesma com retrato diferente).

---

## 4. Fluxo no código

### 4.1 Gatilho no menu

`src/unboxing/scenes/title.py`

- Sem progresso: item `play` → se `seen_prologue` é falso, `play_prologue(game)`; senão, mapa.
- Com progresso: item `new` → `ConfirmScene` → `_new_game` → `save.reset_progress()` → `play_prologue(game)`.

A confirmação (`scenes/confirm.py`) é overlay: escurece o fundo, **foco inicial em “Não”**, rótulo de perigo no Sim. Impede apagar o jogo por um clique.

### 4.2 Função única de entrada

`src/unboxing/scenes/story.py` → `play_prologue`:

```python
def play_prologue(game, then=None) -> None:
    def done():
        game.save.data["seen_prologue"] = True
        game.save.save()
        game.switch(then(game) if then else WorldMapScene(game))
    game.switch(StoryScene(game, game.content.prologue, "story_city", done))
```

`then` permite encadear outra cena (Opções → rever prólogo e voltar às opções). O mapa é o padrão.

### 4.3 Cena de história (`StoryScene`)

Uma lista de painéis, uma imagem padrão, um callback `on_done`.

Comportamento:

1. Opcional: **cartela de capítulo** (~2,1 s) — no prólogo **não** há cartela; ela existe na intro de cada capítulo.
2. Mostra o painel `index`: troca o fundo (`backdrop.set(image)`) e `dialog.show(text, who)`.
3. OK enquanto o texto não terminou: **completa a máquina de escrever** (não pula o painel).
4. OK com o texto completo: próximo painel (som `move`).
5. VOLTAR: **pula o restante** e chama `on_done` — respeito ao jogador que já conhece a história.
6. Bolinhas no canto superior marcam o passo atual.

### 4.4 Caixa de diálogo (`scenes/common.py` → `Dialog`)

- Retângulo inferior largo (`50, 466, 1180, 196`).
- Entra com tween `out_back` (sobe ~40 px).
- **Máquina de escrever**: `visible` cresce com `TEXT_SPEEDS` da configuração (o jogador escolhe a velocidade em Opções).
- Se `who == "box"`: retrato da mascote (`mascot_176`) com leve flutuação senoidal; faixa verde. Senão: só texto, faixa teal (narrador).
- Pílula com o nome (`BOX` / `NARRADOR`).
- Enquanto a voz toca: **quatro barrinhas** ao lado do nome (equalizer).
- Texto justificado com `gfx.paragraph(..., visible=self.visible)` — o recorte é por caractere, **sem refluir linhas** (a quebra é calculada no texto inteiro).
- Quando completa: seta verde pulsando no canto, convite a avançar.
- `show()` chama `game.say(text, who)` → TTS no cache, voz conforme o falante.

### 4.5 Fundo vivo

`gfx.Backdrop`: imagem maior que a tela, **panorâmica lenta** (seno no X e no Y, estilo Ken Burns só com deslocamento, sem zoom). Ao mudar `image` entre painéis: **crossfade 0,7 s** (`previous` + `current` com alfa). Escurecimento e fade inferior já vão “assados” na imagem (`treated`) para o diálogo contrastar.

### 4.6 Persistência

`save.py`: campo `seen_prologue`. Continuar não repete a conversa. Nova partida zera o flag (porque `reset_progress` devolve o dicionário inicial com `seen_prologue: False`).

---

## 5. Padrão a repetir em cada capítulo (além do prólogo)

Não é a “Nova partida”, mas completa a receita: **todo capítulo** também abre com diálogo.

`ChapterFlow.start()`:

1. Cartela deslizante (`chapter_title_card`: número + título + cor, ~2 s).
2. `StoryScene` com `chapter["intro"]` (2 falas da Box, em geral).
3. Só então o minijogo.
4. Depois do quiz, `outro` (uma fala de fechamento).

Para o Letraria, o equivalente seria: prólogo do **mundo** na Nova aventura; **intro curta da fase** ao entrar no Portal das Vogais, etc. (1–2 falas do Léo no bioma).

---

## 6. Como replicar no Letraria

### 6.1 Texto (conteúdo)

Criar por exemplo `content/prologue.json` ou uma chave em `world_01.json`:

```json
{
  "prologue": [
    { "image": "vale_amanhecer", "who": "narrador", "text": "O sol sobe no Vale das Descobertas. As letras ainda dormem nas árvores e nos rios." },
    { "image": "vale_pergunta", "who": "narrador", "text": "Como a boca faz o á? Como a bola se parte em bó e lá? Quem junta isso vira leitor." },
    { "image": "leo_apresenta", "who": "leo", "text": "Oi! Eu sou o Léo. Eu caminho o vale com uma lanterna na antena. Eu não sei todas as letras… mas eu sei procurar." },
    { "image": "lumi_ou_leo", "who": "leo", "text": "Vamos ouvir, olhar a boca, traçar, bater o tambor e montar palavras. Sem pressa. Se precisar, peça ajuda." },
    { "image": "mapa_vale", "who": "leo", "text": "O Portal das Vogais é o primeiro caminho. Quando você quiser, é só entrar!" }
  ]
}
```

Mantenha **cinco painéis**, misturando narrador (lugar + pergunta) e herói (identidade + convite). Frases curtas, vocabulário de criança, sem instrução de joystick no meio.

### 6.2 Cena

Portar a ideia de `StoryScene` + `Dialog`:

- Lista de painéis.
- Fundo ilustrado com panorâmica (o Letraria já tem cartões `letraria_vale` / `letraria_cartao`; pode-se usar uma sequência de JPGs em `assets/art/`).
- Caixa inferior, máquina de escrever, retrato do Léo se `who == "leo"`.
- `app.speak(texto)` já existe; para duas vozes, passar um falante (hoje a voz é única).
- OK completa o texto; OK de novo avança; B/Esc pula o prólogo.
- Ao terminar: `seen_prologue` no save do perfil e `goto("map")`.

### 6.3 Gatilhos no título

Em `scenes/title_scene.py`:

- **Nova aventura:** confirmar (apagar progresso daquele perfil, se houver) → prólogo → mapa.
- **Jogar aventura** na primeira vez do perfil: mesmo prólogo.
- **Jogar aventura** se `seen_prologue`: mapa direto.
- Opcional em Ajustes: “Ouvir a história de novo”.

Não dispare o prólogo no clique do ícone do sistema (isso é a **abertura** do `ABERTURA.md`). Introdução = depois da escolha no menu.

### 6.4 O que não copiar

- Confirmação “Apagar e começar” só faz sentido se Nova aventura **apaga** estrelas. No Letraria, Nova aventura já cria outro perfil — a confirmação pode ser mais leve (“Começar uma nova jornada no vale?”).
- A Box fala de TV Box / IFPB / tributos. O Léo deve falar de letras, boca, vale. A **estrutura** se copia, o **tema** não.
- Não transforme o prólogo em tutorial de controles; o Cidadania Fiscal também não faz isso aí.

### 6.5 Critério de pronto

O jogador consegue contar, em voz alta, **quem é o guia**, **onde se passa** e **qual é o primeiro lugar do mapa**, sem ter jogado uma fase. Se não conseguir, o prólogo está curto demais ou abstrato demais.
