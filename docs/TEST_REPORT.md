# Relatório de testes — versão 1.0

Data da execução no ambiente de desenvolvimento: 15 de outubro de 2026.

## Onde foi executado

- Máquina: Windows 11, Python 3.12.2, pygame-ce 2.5.8 (SDL 2.32.10), numpy 2.5.2.
- Arquitetura do PC: x86-64 (AMD64).
- A TV Box Allwinner H313 / Armbian **não estava disponível**. Nenhum número abaixo foi medido nesse aparelho.

## Testes automatizados

Comando: `py -3.12 -m unittest discover -s tests -v`

Resultado: **25 testes, todos aprovados** (cerca de 3,8 s).

Cobriram:

- banco com 107 palavras e 30 frases, sílabas, rimas e dez fases no JSON;
- uma única resposta correta, variação da posição, ausência de repetição imediata e semente reproduzível;
- subida do apoio após erros, descida após quatro acertos, piso do modo guiado e teto do modo autônomo;
- tempo longo com acerto sem aumentar o apoio;
- save, desbloqueio da fase seguinte, exportação sem o apelido, reinício só do perfil de feira e recuperação de SQLite ilegível;
- falha proposital do mixer de áudio, com o jogo seguindo em silêncio;
- leitura de teclado sem joystick conectado;
- vogal recolhida e entregue na cesta, bolha correta, trilha, forja, ritmo, pausa, saída para o mapa e navegação entre título, ajustes, progresso e mapa.

Comando: `py -3.12 main.py --check`

Resultado: **aprovado**. Com o driver de vídeo de teste do SDL, o programa abriu, desenhou as dez fases, concluiu cada uma pelo caminho de vitória e passou pela tela de resultado.

## Medições no PC de desenvolvimento

Janela real, mixer estéreo a 22050 Hz, após corrigir o formato do áudio para dois canais:

| Momento | FPS aproximado | RAM |
| --- | --- | --- |
| Abertura do processo, antes de animar | — | cerca de 95 MB |
| Título, 1 segundo | 53,6 | 120 MB |
| Fase 5, 1 segundo | 54,9 | 120 MB |
| Título, mapa e fase 1 com o driver de teste | 42 a 60 | 103 a 119 MB |

O projeto no disco, com código, testes e banco exportado, ocupava cerca de **0,32 MB**. Não há pacote de imagens nem de músicas externas.

Esses valores ficaram abaixo das metas de 180 MB de RAM e 50 MB de disco neste PC. **Não comprovam** 30 ou 60 FPS na H313, nem o mesmo uso de RAM sob o Armbian.

## Problemas encontrados e corrigidos durante o desenvolvimento

- O pygame do Windows abriu o mixer em estéreo e recusou o áudio mono. A síntese passou a gerar dois canais.
- Conexões SQLite ficavam abertas no Windows e impediam apagar ou recuperar o arquivo. Cada transação agora fecha a conexão.
- O gerador de fonemas podia ficar sem distratores quando privilegiava pares mínimos. Ele completa a lista e reduz as opções se faltar variedade, sem ficar sem resposta.
- O traçado quebrava ao desenhar um único ponto. Ícones quebravam porque o retângulo do desenho escondia o método de retângulo, e partículas usavam um nome indefinido.

## Limitações que permanecem

- Joystick USB não foi ligado nesta máquina. A ausência do controle foi testada. O mapa dos botões 0, 1 e 3 ainda precisa ser conferido no controle real da feira.
- A pronúncia do `espeak-ng` em português não foi ouvida aqui. No PC, o mixer sintetizado iniciou. A voz depende do que estiver instalado no Armbian.
- Não há captura de microfone. O ritmo usa tecla, clique ou botão do controle.
- A revisão do Portal do Leitor reapresenta traçado, plataforma e sílabas na interface do castelo, para não transformar a revisão num segundo jogo de pulo.
- Os desenhos são vetores originais e leves, não sprites pintados quadro a quadro.
- O aviso "no fast renderer" apareceu apenas com o driver de vídeo de teste. Na janela real do Windows ele não apareceu.

## O que falta medir na H313

- Tempo até o primeiro quadro.
- FPS sustentado no mapa e numa fase de plataforma, com e sem conforto sensorial.
- RAM depois de dez minutos e depois de percorrer as dez fases.
- Áudio HDMI, `espeak-ng -v pt-br` e um joystick USB genérico.
- Leitura a distância na televisão, em 1280×720 e em tela cheia.
