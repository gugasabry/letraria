"""Escada de palavras (Mundo 5, fase 4).

A criança troca uma letra por vez até a palavra de origem virar a de destino.
Cada troca precisa formar uma palavra que existe: o dicionário abaixo traz
palavras comuns de quatro letras, sem acento, para a roleta A–Z bastar.
"""

from __future__ import annotations

from collections import deque

LADDER_WORDS = frozenset("""
ALMA ALTO AMOR ANEL ASAS AULA AVES
BALA BECO BELA BELO BICO BIFE BOBO BOCA BOIA BOLA BOLO BOTA BOTE BOTO BULE
CABO CACO CAJU CALA CALO CAMA CANA CANO CAPA CARA CARO CASA CASO CAVA CEDO CEGO CEIA CELA CENA CERA
CIMA COCO COLA COLO COMO COPO CORO COVA CUBO CUCA CURA
DADO DAMA DATA DEDO DICA DOCE DOIS DONA DONO DUAS DUNA
FACA FADA FALA FAMA FARO FATO FAVO FEIA FEIO FERA FIGO FILA FINA FINO FITA FOCA FOGO FOME FORA FUGA FUMO
FURO
GALO GATA GATO GELO GEMA GIRO GOLA GOLE GOMA GOTA GULA
ILHA JACA JATO JOGO JOIA JUBA
LADO LAGO LAMA LATA LAVA LEVE LIGA LIMA LISO LIXO LOBO LOGO LOJA LONA LOTE LUAR LUAS LUPA LUTA LUVA
MACA MAGO MAIO MALA MAPA MATA MATO MEDO MEIA MEIO MENU MESA MICO MIMO MINA MITO MODA MOFO MOLA MOLE
MOTO MUDO MULA MURO
NABO NADA NATA NAVE NETA NETO NOME NOTA NOVA NOVE NOVO NUCA
OITO OLHO ONDA ONZE OVOS
PAGO PANO PAPO PATA PATO PELA PELE PELO PENA PERA PESO PICO PINO PIPA PISO POLO POTE POVO PULO PUMA
PURO
RAIO RAMO RATO REDE REMO RICO RIFA RIMA RISO RODA ROLO ROSA ROTA RUGA RUIM RUMO
SACO SAIA SALA SAPO SECA SECO SEDA SELA SELO SETE SINO SOCO SODA SOLA SOLO SOMA SONO SOPA SUCO SUJO
SUOR
TACO TATU TEIA TELA TETO TIPO TIRA TOCA TODO TOPO TUBO TUDO
UNHA UVAS
VACA VALE VASO VELA VIDA VILA VIVA VIVO VOTO
ZERO
""".split())

# Origem e destino de cada desafio. O teste confere que o menor caminho tem
# exatamente uma troca por letra diferente: nenhum passo precisa de desvio.
LADDER_EASY = (
    ("BOLA", "MALA"), ("GATO", "PATA"), ("BOTA", "MOTO"), ("GATO", "MOTO"),
    ("FOCA", "VACA"), ("MALA", "PATA"), ("CASA", "MAPA"), ("LATA", "LUVA"),
    ("BOLO", "COCO"), ("CAPA", "LAMA"), ("BOCA", "NOTA"), ("SELO", "VELA"),
)
LADDER_PUZZLES = (
    ("CASA", "TELA"), ("SAPO", "PATA"), ("GELO", "SALA"), ("FACA", "VILA"),
    ("TEIA", "VILA"), ("DEDO", "MURO"), ("MALA", "SOPA"), ("GOLA", "LATA"),
    ("MICO", "PATO"), ("CANA", "LUVA"), ("BOCA", "TELA"), ("GELO", "PERA"),
)


def neighbors(word: str, words=LADDER_WORDS) -> list[str]:
    found = []
    for index in range(len(word)):
        for code in range(ord("A"), ord("Z") + 1):
            char = chr(code)
            if char != word[index]:
                candidate = word[:index] + char + word[index + 1:]
                if candidate in words:
                    found.append(candidate)
    return found


def shortest_path(source: str, target: str, words=LADDER_WORDS) -> list[str] | None:
    """Menor sequência de palavras, de uma letra por vez (BFS)."""
    if source == target:
        return [source]
    previous = {source: None}
    queue = deque([source])
    while queue:
        word = queue.popleft()
        for nxt in neighbors(word, words):
            if nxt in previous:
                continue
            previous[nxt] = word
            if nxt == target:
                path = [nxt]
                while previous[path[-1]] is not None:
                    path.append(previous[path[-1]])
                return path[::-1]
            queue.append(nxt)
    return None


def distance(a: str, b: str) -> int:
    return sum(1 for x, y in zip(a, b) if x != y)
