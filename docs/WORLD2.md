# Segundo mundo e atividades novas

O mapa já mostra dois portais fechados: **Floresta das Sílabas Complexas** e **Cidade das Frases**. Eles estão em `future_worlds` dentro de `content/worlds/world_01.json`.

## Reaproveitar uma atividade

Uma fase nova pode usar uma classe que já existe. O ponto de registro é o dicionário `PHASES` em `scenes/phases/__init__.py`. O JSON da fase aponta o título, o objetivo, a habilidade e o bioma (`portal`, `river`, `trail`, `atelier`, `bridge`, `forge`, `clearing`, `station`, `market`, `castle`).

Para um mundo inteiro, copie a estrutura de `world_01.json`, dê outros identificadores de fase e ensine `load_world()` a ler esse arquivo quando o portal deixar de estar em "em breve".

## Atividade nova

1. Crie uma subclasse de `PhaseBase`.
2. Implemente `make_challenge`, `prepare`, `play` e `draw_world`.
3. Use `succeed()` e `miss()` para o registro adaptativo. Não conte o tempo como erro.
4. Garanta conclusão por teclado e por joystick, com dica em H.
5. Acrescente um teste que resolva a fase pela ação do jogador, como em `tests/test_flow.py`.

## Conteúdo novo

Palavras e frases ficam fora do desenho da fase. O gerador já sabe montar vogal, fonema, letra inicial, traçado, plataforma, sílaba, ritmo, ordem, feira, rima e frase. Uma palavra nova passa a poder aparecer nessas atividades assim que o registro e o ícone existem.

Não gere rima pela terminação escrita. Inclua o par em `RHYME_PAIRS` só depois de conferir a pronúncia.

## O que deixar para a 1.1

- Seleção visual dos mundos 2 e 3, hoje apenas anunciados.
- Sílabas complexas (encontros, dígrafos além dos já marcados) como progressão própria.
- Gravação opcional de microfone, se um teste na TV Box mostrar um dispositivo estável e leve.
- Ajuste fino de FPS depois da medição na H313.
