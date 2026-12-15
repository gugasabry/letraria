# Banco de conteúdo

A fonte editável é `data/pedagogical_db.py`. `content/word_bank.json` é a exportação gerada por `python tools/export_content.py`. `content/activity_rules.json` guarda os limiares do apoio. `content/worlds/world_01.json` descreve as dez fases.

Cada palavra tem identificador, grafia, maiúsculas, minúsculas, sílabas, letra inicial, fonema inicial, chave de rima, ícone, nível, habilidades, frase de exemplo e forma falada. As sílabas concatenadas precisam ser iguais à palavra. Isso é conferido ao carregar o módulo e de novo em `validate_content()`.

O banco inicial tem 107 palavras e 30 frases funcionais. Há pares de rima marcados à mão, como PATO/GATO e MALA/SALA. Palavras que rimam de verdade, mas não são o par pedido, não entram como distrator. CASA e CENA não compartilham fonema: uma começa com /k/ e a outra com /s/. GELO não é tratado como o mesmo som de GATO.

O gerador varia a palavra, os distratores, a ordem e a quantidade de alternativas (2, 3 ou 4, conforme o apoio). Ele não inventa sílaba nem muda acento.

Para incluir uma palavra:

1. Acrescente o registro com a separação silábica revista.
2. Desenhe o ícone com o mesmo identificador em `graphics/icons.py`.
3. Rode os testes de conteúdo.
4. Exporte o JSON se quiser a cópia para leitura fora do código.
