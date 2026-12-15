# Arquitetura

O jogo é uma aplicação pygame-ce. O núcleo não conhece as palavras de cada fase: isso fica no banco pedagógico e no JSON do mundo.

```text
main.py                 entrada, --check e --diagnose
config.py               nome do jogo, resolução, paletas
core/app.py             loop, cenas, tela cheia, perfil
core/input_manager.py   teclado, mouse e joystick
core/audio_engine.py    música, efeitos e narração
core/adaptive_engine.py apoio de 0 a 4
core/save_manager.py    SQLite em pasta do usuário
core/diagnostics.py     RAM e plataforma
data/pedagogical_db.py  palavras, frases, rimas e gerador
content/                regras, mundo e exportação JSON
graphics/               cenário, personagens, ícones
scenes/                 título, mapa, ajustes, progresso, resultado
scenes/phases/          as dez fases
tests/                  unittest
tools/                  diagnóstico e exportação
```

## Loop

A resolução lógica é 1280×720, com `pygame.SCALED` e tela cheia opcional. O relógio limita a 60 quadros. O tempo de cada quadro é limitado a 50 ms para um travamento não gerar um salto enorme.

Fundos, ícones e textos estáticos ficam em cache. Trocar de tema ou de conforto sensorial esvazia o cache de cenário. Partículas têm teto e são descartadas ao sair da fase.

## Conteúdo e acaso

`ChallengeGenerator` só recombina registros validados. Ele não altera a grafia nem a separação silábica. Cada desafio tem uma resposta correta, distratores de outro fonema ou de outra letra, e a posição da resposta alterna. A semente padrão muda a cada entrada na fase. `LETRARIA_SEED` torna a partida reproduzível.

`validate_content()` recusa palavra duplicada, sílaba que não reconstitui a palavra, rima incoerente e frase com lacuna inválida.

## Adaptação

O modo padrão é **adaptativo**. Dois erros recentes, ou um erro lento, sobem um nível de apoio. Quatro acertos seguidos sem dica descem um nível. O tempo sozinho não aumenta o apoio. Pedir ajuda sobe um nível e não conta como erro.

- 0 — exploração
- 1 — destaque da alternativa
- 2 — seta e menos estímulos
- 3 — menos opções e texto extra
- 4 — demonstração guiada

O modo **guiado** não desce abaixo de 2. O modo **autônomo** não passa de 1. Errar não tira vida, não fecha a fase e não apaga o progresso.

## Perfis

A nova aventura entra com o perfil Jogador, sem pedir apelido. A exportação em JSON e CSV traz só contagens por habilidade e por fase. O autoteste ainda usa um perfil interno de demonstração, separado dos demais.

## Como acrescentar o segundo mundo

1. Crie `content/worlds/world_02.json` no mesmo formato de `world_01.json`, com fases e a chave `key` de uma atividade já existente (`vowels`, `echoes`, `trail`, `tracing`, `bridges`, `forge`, `rhythm`, `train`, `market`, `portal`) ou de uma classe nova.
2. Se a atividade for nova, implemente a fase em `scenes/phases/` herdando `PhaseBase` e registre-a em `PHASES`.
3. Palavras novas entram em `data/pedagogical_db.py`, com sílabas que, juntas, formam a palavra, e um desenho em `graphics/icons.py`. Rode `validate_content()` e `tools/export_content.py`.
4. No mapa, troque o item correspondente de `future_worlds` para uma entrada jogável e carregue o JSON novo em `load_world()` ou numa lista de mundos.

O núcleo do loop, do áudio, do save e do apoio não precisa ser reescrito para reutilizar uma atividade.
