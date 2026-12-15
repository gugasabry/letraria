# Licenças

O código, os desenhos procedurais, a música sintetizada e os efeitos sonoros deste repositório são originais do projeto Letraria e acompanham o código-fonte para uso educacional e de pesquisa no contexto do projeto.

A trilha de fundo usa faixas do Uppbeat em `uppbeat/` e `assets/music/` (banquet, secrets, aspire, dreambird, sandbox), para uso educacional neste projeto. Sem esses MP3, o jogo volta à música sintetizada. Os ícones, o personagem Léo e os cenários continuam desenhados em tempo de execução.

## Dependências

| Componente | Licença | Observação |
| --- | --- | --- |
| Python | PSF License | Runtime |
| pygame-ce | LGPL 2.1 | Janela, desenho, áudio e joystick, via SDL2 |
| SDL2 | zlib | Distribuída com o pygame-ce |
| numpy | BSD 3-Clause | Síntese da música e dos efeitos |

## Narração opcional do sistema

Se `espeak-ng` estiver instalado, o jogo chama o executável local com a voz `pt-br`. O eSpeak NG tem licença GPL-3.0 e **não é copiado para este repositório**. Sem ele, o programa tenta `pyttsx3` (voz já instalada no sistema) e, se nada estiver disponível, segue apenas com texto na tela.

Fontes usadas na tela são as fontes já instaladas no sistema (DejaVu, Liberation, Segoe UI ou Arial), com fallback para a fonte padrão do pygame. Nenhuma fonte é baixada em tempo de execução.
