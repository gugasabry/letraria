# Fases do Vale das Descobertas — abordagens pedagógicas

Este documento descreve **o que** cada fase ensina, **como** ensina e **por que** a mecânica foi escolhida. Serve de receita para replicar as mesmas metodologias em novos mundos (vogais, consoantes, sílabas, palavras e, depois, frases).

O Mundo 1 está em `content/worlds/world_01.json`. O banco de palavras, sílabas e frases está em `data/pedagogical_db.py`. As regras de apoio estão em `content/activity_rules.json`. O motor adaptativo está em `core/adaptive_engine.py`.

---

## 1. Visão geral da escada de aprendizagem

As dez fases formam uma **progressão da menor unidade para a maior**, no espírito da consciência fonológica e da alfabetização fônica, sem virar cartilha:

| Ordem | Unidade | Fase | Habilidade (`skill`) |
|------:|---------|------|----------------------|
| 1 | Vogal (letra + som) | Portal das Vogais | `vogais` |
| 2 | Fonema inicial (sem nomear a letra) | Ecos do Bosque | `fonemas` |
| 3 | Letra inicial (grafema) | Trilha das Letras | `letra_inicial` |
| 4 | Começo da palavra (mundo 5: troca de letras) | Começo perdido / Escada de Palavras | por mundo |
| 5 | Letras em sequência na palavra | Pontes do Vale | `letras` |
| 6 | Sílaba CV (consoante + vogal) | Oficina das Sílabas | `silabas` |
| 7 | Contagem silábica (consciência fonológica) | Canto do Passarinho | `consciencia_fonologica` |
| 8 | Ordem das sílabas | Trem das Sílabas | `ordem_silabica` |
| 9 | Leitura de palavra e rima | Feira das Palavras | `leitura_palavra` / `rima` |
| 10 | Frase curta (lacuna, ordem, sentido) | Portal do Leitor | `frase` |

A regra de ouro: **não se pula etapa**. Novos mundos devem repetir esta escada com outro recorte (por exemplo: só a vogal A; depois consoantes de um ponto de articulação; depois sílabas complexas; depois frases temáticas).

Mundos previstos em `world_01.json`:

- Floresta das Sílabas Complexas (`soon`)
- Cidade das Frases (`soon`)

---

## 2. Princípios comuns a todas as fases

### 2.1 Multissensorial, com a voz no centro

Cada rodada nasce com um campo `spoken` (o que a amiga fala) e um `hint_spoken` (o que ela diz se a criança pedir ajuda). A fala usa **nome aberto da letra** (`á`, `bê`, `ême`), nunca o som átono que o sintetizador faria com “A”. Sílabas são faladas com `say_syllable` (ex.: “bê-á” vira um pedaço ouvido, não soletrado letra a letra quando o objetivo é a sílaba).

Há um **widget de boca** (`mouth`: `OPEN_WIDE`, `ROUND_LIPS`, `BILABIAL`, etc.) nas fases em que o ponto de articulação importa. Figura + som + gesto da boca + movimento do herói.

### 2.2 Corpus fechado, nunca gerado à força

O gerador **só recombina** registros revisados. Palavras têm sílabas conferidas (`"".join(syllables) == word`). Frases têm `tiles` na ordem correta. O código não inventa grafia. Novos mundos devem acrescentar entradas no mesmo formato, não um gerador livre.

Campos de uma palavra:

- `syllables`, `initial`, `phoneme`, `rhyme`, `level` (1–3), `skills`, `example`, `spoken`, `icon`

### 2.3 Apoio adaptativo (0 a 4), reversível

O apoio **sobe com erro** (2 erros na janela, ou erro lento) e **desce com acertos seguidos sem dica** (4 acertos). Pedir ajuda sobe um degrau **sem contar como erro**.

| Nível | O que a tela faz | Método |
|------:|------------------|--------|
| 0 | Só o pedido falado | Autonomia |
| 1 | Destaca a resposta / mostra texto extra | Pista visual |
| 2 | Seta dourada no alvo | Modelagem espacial |
| 3 | Menos opções (2–3 cartas) | Simplificação |
| 4 | Demonstra a resposta se a criança confirmar | Scaffolding máximo |

Modos: `adaptativo` (0–4), `guiado` (piso 2), `autonomo` (teto 1).

Quantidade de alternativas (`alt_counts`): apoio 0–1 → 3 ou 4 opções; 2 → 3; 3 → 2 ou 3; 4 → 2.

### 2.4 Rodadas curtas e feedback imediato

Cada fase tem 3 rodadas (apoio alto) ou 4 (apoio baixo). Acerto: elogio falado, partícula, próxima rodada. Última rodada: vitória, estrelas, mapa. Erro: a tarefa **permanece**; a fala explica o critério (“começa com outro som”), sem humilhar.

### 2.5 Como replicar um “tipo de fase” em outro mundo

1. Defina a **unidade** (vogal, consoante, sílaba, palavra, frase).
2. Copie a mecânica da fase correspondente (movimento, cartas, ritmo, ordem).
3. Troque só o **corpus** e o **falado**.
4. Mantenha `skill`, boca, dica e níveis de apoio.
5. Não misture dois critérios na mesma rodada (ex.: não peça “letra B” numa fase de fonema).

---

## 3. Fase 1 — Portal das Vogais

**Objetivo.** Reconhecer A, E, I, O, U como letras-som distintas e levá-las ao lugar certo.

**Metodologia.** Correspondência grafema–fonema das vogais; classificação; manipulação concreta (pegar e soltar). Duas variantes na mesma fase:

1. **Letra → cesta:** “Pegue a bolinha á e leve até a caixinha á.”
2. **Figura → vogal inicial:** mostra ícone (asa, ovo, uva…) e pede a primeira vogal.

**Como joga.** Orbes flutuantes das cinco vogais. Cinco cestas coloridas (A vermelho, E laranja, I amarelo, O verde, U azul). O herói anda, pega uma letra e a deposita. Linha tracejada e seta guiam até a cesta da letra carregada.

**O que está sendo ensinado.** Identidade da vogal (nome falado aberto), discriminação visual A/E/I/O/U, associação a palavra que começa por vogal.

**Por que esta mecânica.** O gesto de “levar até a caixa” materializa a classificação. Cores fixas viram âncora visuoespacial.

**Apoio.** Destaca a orbe e a cesta certas; seta; no máximo demonstra pegando a resposta.

**Receita para outro mundo (ex.: só A, ou consoantes).** Cinco (ou menos) alvos-cesta + orbes do mesmo conjunto. Troque o alfabeto; mantenha pegar/soltar e fala do nome da letra.

---

## 4. Fase 2 — Ecos do Bosque (fonema inicial)

**Objetivo.** Associar **som inicial**, não o nome da letra. O gerador documenta: *“Pede outra figura com o mesmo fonema inicial, sem usar o nome da letra.”*

**Metodologia.** Consciência fonêmica (identidade do fonema inicial); pares mínimos (`b/p`, `f/v`, `t/d`…) entram como distratores próximos quando possível. Boca na lateral mostra o gesto articulatório (`BILABIAL` para /b/, etc.).

**Como joga.** À esquerda: boca + figura-cue. À direita: bolhas que sobem com outras figuras. Estourar a bolha que **começa com o mesmo som** da cue. Texto da palavra só aparece com apoio ≥ 1, para não virar leitura precoce.

**O que está sendo ensinado.** “Bola” e “bolo” compartilham /b/; “pato” é outro som. Fonema ≠ letra (casa pode ser /k/).

**Por que esta mecânica.** Bolhas móveis pedem atenção ao som, não a uma lista estática. A boca ancora o ponto de articulação.

**Receita.** Cue falada + 2–4 figuras; uma compartilha o `phoneme`; as outras não. Nunca diga “é a letra Bê” nesta fase.

---

## 5. Fase 3 — Trilha das Letras (letra inicial)

**Objetivo.** Passar do som para o **grafema**: “o que começa com a letra ême?”

**Metodologia.** Correspondência letra–palavra no vocabulário concreto. Ainda há figura; a letra grande na placa é o critério explícito.

**Como joga.** Placa com uma letra. Duas a quatro cartas-figura. Escolher a que começa com aquela letra. Se acertar, o herói caminha um trecho da trilha (ritual de avanço).

**Diferença da fase 2.** Aqui se **nomeia a letra**. Na 2, só o som. A sequência 2 → 3 é som-depois-letra.

**Receita.** Letra-alvo + figuras cujo `initial` coincide ou não. Palavras nível 1–2. Apoio alto: mostra o nome escrito na carta.

---

## 6. Fase 4 — Varinha (traçado, mundos 1 a 4) e Escada de Palavras (mundo 5)

**Objetivo (mundos 1–4).** Interiorizar o **gesto da escrita** (ordem e sentido dos traços), não caligrafia perfeita. Mundo 1: vogal; 2: consoante; 3: sílaba; 4: palavra curta com figura.

**Como joga.** A letra bastão aparece como uma trilha branca. O traço da vez mostra o número de início, uma seta do sentido e estrelas espalhadas por igual ao longo do caminho (retas e curvas). A varinha precisa passar perto da próxima estrela; o verde acompanha a varinha. Os outros traços mostram só o número de início.

**Receita.** `LETTER_PATHS` (em `data/pedagogical_db.py`) descreve cada traço com retas e arcos (`_line`, `_arc`) numa caixa de altura 100. A letra de fundo é desenhada com esses mesmos traços, então as estrelas nunca saem dela, seja qual for a fonte da máquina. Raio de acerto maior com apoio alto; no difícil, só a próxima estrela aparece.

**Objetivo (mundo 5).** Ler e escrever palavras trocando **uma letra por vez**: origem e destino de quatro letras (CASA → CALA → CELA → TELA).

**Como joga.** O Léo voa até a letra escolhida e abre a roleta com o alfabeto; X troca a letra. A troca só vale se formar palavra do dicionário (`data/word_ladder.py`); senão conta como erro e a roleta continua aberta. O botão Desfazer, depois da última letra, volta a última troca; com a roleta aberta, a Bola fecha a roleta. As regras são faladas na primeira rodada; a dica fala a próxima palavra do menor caminho. As duas primeiras rodadas têm 2 trocas, as seguintes 3.

---

## 7. Fase 5 — Pontes do Vale (letras na ordem da palavra)

**Objetivo.** Recolher as letras **na ordem da palavra** (decomposição grafêmica).

**Metodologia.** Análise fonológica/ortográfica da palavra: da figura à sequência de letras. Três estágios internos (`level` 0, 1, 2):

0. Letras na ordem, sem isca.
1. Letras embaralhadas no campo.
2. Entram **decoys** (letras que não pertencem à palavra).

**Como joga.** Figura + slots da palavra no topo. O herói anda no campo e toca as orbes. Letra errada ou isca: “A próxima letra é Pê.” Palavra completa: sucesso.

**Receita.** Palavras curtas (até 6 letras). Mostre sempre a figura. A ordem é o critério, não a velocidade.

---

## 8. Fase 6 — Oficina das Sílabas (CV)

**Objetivo.** Compor uma sílaba canônica **consoante + vogal** (BA, ME, TO…).

**Metodologia.** Síntese silábica; princípio alfabético no grão da sílaba. Famílias em `SYLLABLE_FAMILIES`. Com muito apoio, o conjunto cai para M, P, B, T, L (alta frequência, fácil articulação).

**Como joga.** Máquina mostra `Forme BA`. Uma fileira de consoantes, outra de vogais. Escolher uma de cada. Junção certa: animação de fusão e fala da sílaba. Junção errada: “Esta junção forma BO.” — o erro ensina o produto.

**Receita.** Duas esteiras (C e V). Fale a sílaba-alvo (`say_syllable`). Não peça ditongos ou encontros consonantais neste molde; isso é mundo seguinte.

---

## 9. Fase 7 — Canto do Passarinho (consciência silábica)

**Objetivo.** **Segmentar** a palavra em sílabas pelo ritmo do corpo (uma batida por pedaço).

**Metodologia.** Consciência fonológica silábica (contar e recitar sílabas), anterior à leitura fluente. A fala antecipa os pedaços: “Escute os pedacinhos de bola: bó, lá. Bata uma vez para cada um.”

**Como joga.** Figura da palavra. Tambor. Cada toque (Enter/A) fala a próxima sílaba e desenha um bloco. Número certo de toques: revela a palavra escrita e **espera 1,8 s** para a criança ver o recorte. Toques a mais: recomeça, sem pressa.

**Receita.** Palavras de 2 sílabas no apoio alto; até 4 no baixo. Nunca use palavra monossílaba aqui. O atraso após o último toque faz parte da pedagogia.

---

## 10. Fase 8 — Trem das Sílabas (ordem)

**Objetivo.** **Sintetizar** a palavra: colocar sílabas na ordem certa.

**Metodologia.** Complemento da fase 7 (lá segmenta, aqui junta). Há sílabas-isca quando o apoio não é máximo. A figura permanece visível; a fala **não soletra a palavra inteira** no pedido (“Olha a figurinha e coloque as sílabas na ordem”), para forçar a análise da imagem.

**Como joga.** Vagões vazios no tamanho da palavra. Pool de sílabas embaralhadas. Confirmar encaixa um vagão. Seta para baixo desfaz o último. Ordem certa: a ponte se completa e o herói atravessa.

**Receita.** Tiles = sílabas da palavra + 0–2 iscas. Permitir desfazer. Critério: igualdade da lista `answer`.

---

## 11. Fase 9 — Feira das Palavras (leitura e rima)

**Objetivo.** Ler a palavra como unidade e, numa rodada, perceber **rima**.

**Metodologia.** Duas modalidades sorteadas nas rodadas de mercado:

- `ler`: placa com a palavra escrita → achar a figurinha.
- `escrever`: figurinha → achar a palavra escrita.

A **terceira rodada é sempre rima** (`rhyme_round`): “O que rima com PATO?” (gato). Rimas vêm de `RHYME_PAIRS` revisados (mesma terminação `rhyme`, ex. ATO). Com pouco apoio, as cartas de rima podem ser só figura.

**Como joga.** Banner da feira + cartas. Escolha por foco e confirmação.

**Receita.** Separe “ler palavra” de “rima” em rodadas distintas. Não misture rima visual (olho/folha) com rima sonora se o corpus não garantir o som.

---

## 12. Fase 10 — Portal do Leitor (frases)

**Objetivo.** Subir para a **frase**: sentido, ordem e lacuna. Fecha o vale e revisa a jornada.

**Metodologia.** Três tipos, montados na entrada:

| Tipo | Apoio alto | Apoio baixo | O que ensina |
|------|------------|-------------|--------------|
| `lacuna` (cloze) | sim | sim | Palavra que falta no recado |
| `ordem` | não (fica só lacuna) | sim | Sintaxe simples (artigos, verbo, objeto) |
| `sentido` | sim | sim | Frase falada/escrita ↔ figura |

Frases em `SENTENCES`: `tiles` na ordem, `blank`, `distractors`, `image`, `spoken`. Ex.: “O gato bebe leite.”

**Como joga.** Figura + faixa com o recado. Cartas (lacuna/sentido) ou trilhos de palavras (ordem). Erro: o recado continua; dica fala a frase completa.

Há um gerador `review_plan` para puxar habilidades fracas — reservado para mundos de revisão.

**Receita para a Cidade das Frases.** Ampliar `SENTENCES` com tema novo (escola, casa, natureza). Manter frases curtas, vocabulário já visto nas fases 1–9 daquele mundo. Três modos: cloze, ordem, match figura.

---

## 13. Como montar o próximo mundo (checklist)

1. **Tema e recorte.** Ex.: Mundo A (só palavras com A tônico); Mundo das consoantes surdas/sonoras; Mundo de encontros (pra, bra); Mundo de frases da escola.
2. **Escada.** Repita as 10 habilidades, mesmo que algumas fases durem menos. Não comece por frase.
3. **Corpus.** Palavras com sílabas conferidas, ícones, `phoneme` distinto de `initial` quando a língua exigir (C de casa = /k/, C de cena = /s/).
4. **Fala.** Nome aberto de letras; sílabas ditas como pedaço; frases naturais.
5. **Apoio.** Os mesmos 5 degraus. Menos cartas, seta, demonstração.
6. **Mapa.** Uma trilha, fases numeradas, desbloqueio em sequência, 3 estrelas por fase.
7. **Introdução.** A abertura está em `scenes/boot_scene.py`. A conversa depois de Nova aventura está em `content/story.json` e `scenes/story_scene.py`.

O gerador já está separado da cena: um mundo novo pode apontar outro JSON de palavras e reutilizar `VowelPhase`, `BubblePhase`, etc., ou clonar a cena com outro `biome` e outra música.
