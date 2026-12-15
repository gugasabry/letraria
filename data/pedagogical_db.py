"""Banco pedagógico dos cinco mundos.

A escrita, a separação silábica e as rimas são dados revisados.
O gerador (data/worlds.py) só recombina esses registros; nunca altera a grafia.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RULES_PATH = ROOT / "content" / "activity_rules.json"

VOWELS = ("A", "E", "I", "O", "U")
VOWEL_PLAIN = {"Á": "A", "Â": "A", "Ã": "A", "É": "E", "Ê": "E", "Í": "I", "Ó": "O", "Ô": "O", "Ú": "U"}
# Nome falado da letra. Sem o acento, o sintetizador reduz o A a um "a" átono.
LETTER_NAME = {
    "A": "á", "E": "é", "I": "í", "O": "ó", "U": "ú",
    "B": "bê", "C": "cê", "D": "dê", "F": "éfe", "G": "gê",
    "L": "éle", "M": "ême", "N": "êne", "P": "pê", "R": "érre",
    "S": "ésse", "T": "tê", "V": "vê", "J": "jota",
}
_OPEN_VOWEL = str.maketrans({
    "a": "á", "e": "é", "i": "í", "o": "ó", "u": "ú",
    "A": "á", "E": "é", "I": "í", "O": "ó", "U": "ú",
})
CONSONANTS = ("B", "C", "D", "F", "G", "J", "L", "M", "N", "P", "R", "S", "T", "V")

MOUTH = {
    "a": "OPEN_WIDE",
    "e": "SMILE_MID",
    "i": "SMILE_MID",
    "o": "ROUND_LIPS",
    "u": "ROUND_LIPS",
    "b": "BILABIAL",
    "p": "BILABIAL",
    "m": "BILABIAL",
    "f": "LABIODENTAL",
    "v": "LABIODENTAL",
    "t": "ALVEOLAR",
    "d": "ALVEOLAR",
    "n": "ALVEOLAR",
    "s": "ALVEOLAR",
    "z": "ALVEOLAR",
    "l": "ALVEOLAR",
    "r": "ALVEOLAR",
    "k": "VELAR",
    "g": "VELAR",
    "j": "ALVEOLAR",
    "ch": "ALVEOLAR",
    "lh": "ALVEOLAR",
    "nh": "ALVEOLAR",
}

# Pares mínimos usados só quando o critério é o fonema, nunca a letra.
MINIMAL_PAIRS = (("b", "p"), ("f", "v"), ("t", "d"), ("k", "g"), ("s", "z"), ("m", "n"))

# Letra bastão para o traçado: altura 0 (topo) a 100 (base). Cada traço é feito de
# retas e arcos e vira uma lista densa de pontos; a fase desenha a letra de fundo
# com esses mesmos traços, então o caminho nunca sai da letra (em qualquer fonte).
def _line(start, end):
    return [start, end]


def _arc(cx, cy, rx, ry, start, end):
    """Arco de elipse; ângulos em graus, 0 = direita, 90 = topo (sentido anti-horário na tela)."""
    steps = max(2, int(abs(end - start) / 6))
    points = []
    for index in range(steps + 1):
        angle = math.radians(start + (end - start) * index / steps)
        points.append((round(cx + rx * math.cos(angle), 2), round(cy - ry * math.sin(angle), 2)))
    return points


def _stroke(*parts):
    points = []
    for part in parts:
        for point in part:
            if not points or math.dist(points[-1], point) > 0.01:
                points.append(point)
    return points


LETTER_PATHS = {
    "A": [_stroke(_line((50, 0), (14, 100))), _stroke(_line((50, 0), (86, 100))),
          _stroke(_line((27.3, 63), (72.7, 63)))],
    "E": [_stroke(_line((22, 0), (22, 100))), _stroke(_line((22, 0), (76, 0))),
          _stroke(_line((22, 50), (68, 50))), _stroke(_line((22, 100), (76, 100)))],
    "I": [_stroke(_line((50, 0), (50, 100)))],
    "O": [_stroke(_arc(50, 50, 38, 50, 90, 450))],
    "U": [_stroke(_line((16, 0), (16, 62)), _arc(50, 62, 34, 38, 180, 360), _line((84, 62), (84, 0)))],
    "B": [_stroke(_line((20, 0), (20, 100))),
          _stroke(_line((20, 0), (54, 0)), _arc(54, 24, 24, 24, 90, -90), _line((54, 48), (20, 48))),
          _stroke(_line((20, 48), (58, 48)), _arc(58, 74, 26, 26, 90, -90), _line((58, 100), (20, 100)))],
    "C": [_stroke(_arc(54, 50, 38, 50, 40, 320))],
    "D": [_stroke(_line((20, 0), (20, 100))),
          _stroke(_line((20, 0), (40, 0)), _arc(40, 50, 44, 50, 90, -90), _line((40, 100), (20, 100)))],
    "F": [_stroke(_line((24, 0), (24, 100))), _stroke(_line((24, 0), (78, 0))), _stroke(_line((24, 48), (68, 48)))],
    "G": [_stroke(_arc(52, 50, 38, 50, 40, 360)), _stroke(_line((90, 50), (60, 50)))],
    "J": [_stroke(_line((70, 0), (70, 66)), _arc(46, 66, 24, 34, 0, -165))],
    "L": [_stroke(_line((26, 0), (26, 100)), _line((26, 100), (78, 100)))],
    "M": [_stroke(_line((12, 100), (12, 0)), _line((12, 0), (50, 64)), _line((50, 64), (88, 0)), _line((88, 0), (88, 100)))],
    "N": [_stroke(_line((18, 100), (18, 0)), _line((18, 0), (82, 100)), _line((82, 100), (82, 0)))],
    "P": [_stroke(_line((22, 0), (22, 100))),
          _stroke(_line((22, 0), (54, 0)), _arc(54, 27, 27, 27, 90, -90), _line((54, 54), (22, 54)))],
    "R": [_stroke(_line((22, 0), (22, 100))),
          _stroke(_line((22, 0), (54, 0)), _arc(54, 26, 26, 26, 90, -90), _line((54, 52), (22, 52))),
          _stroke(_line((46, 52), (84, 100)))],
    "S": [_stroke(_arc(50, 25, 32, 25, 25, 270), _arc(50, 75, 34, 25, 90, -150))],
    "T": [_stroke(_line((12, 0), (88, 0))), _stroke(_line((50, 0), (50, 100)))],
    "V": [_stroke(_line((14, 0), (50, 100)), _line((50, 100), (86, 0)))],
}


def _w(word, syllables, initial, phoneme, rhyme, level, skills, example, spoken=None):
    joined = "".join(syllables)
    if joined.casefold() != word.casefold():
        raise ValueError(f"Sílabas de {word!r} formam {joined!r}")
    return {
        "id": word.casefold(),
        "word": word,
        "upper": word.upper(),
        "lower": word.lower(),
        "syllables": list(syllables),
        "initial": initial,
        "phoneme": phoneme,
        "rhyme": rhyme,
        "icon": word.casefold(),
        "level": level,
        "skills": list(skills),
        "example": example,
        "spoken": spoken or word,
    }


WORDS = [
    _w("bola", ["bo", "la"], "B", "b", "OLA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "A bola rola no campo."),
    _w("casa", ["ca", "sa"], "C", "k", "ASA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "A casa tem uma porta."),
    _w("pato", ["pa", "to"], "P", "p", "ATO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "O pato nada no rio."),
    _w("gato", ["ga", "to"], "G", "g", "ATO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "O gato bebe leite."),
    _w("mala", ["ma", "la"], "M", "m", "ALA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A mala está na porta."),
    _w("faca", ["fa", "ca"], "F", "f", "ACA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A faca fica na mesa."),
    _w("dado", ["da", "do"], "D", "d", "ADO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "O dado cai no chão."),
    _w("sapo", ["sa", "po"], "S", "s", "APO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "O sapo pula na lagoa."),
    _w("vaca", ["va", "ca"], "V", "v", "ACA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A vaca bebe água."),
    _w("bolo", ["bo", "lo"], "B", "b", "OLO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "O menino come bolo."),
    _w("lata", ["la", "ta"], "L", "l", "ATA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A lata está fechada."),
    _w("mapa", ["ma", "pa"], "M", "m", "APA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "O mapa mostra o vale."),
    _w("pipa", ["pi", "pa"], "P", "p", "IPA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "A pipa sobe no céu."),
    _w("dedo", ["de", "do"], "D", "d", "EDO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "O dedo aponta a letra."),
    _w("foca", ["fo", "ca"], "F", "f", "OCA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "A foca nada no mar."),
    _w("lupa", ["lu", "pa"], "L", "l", "UPA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "A lupa aumenta o desenho."),
    _w("mesa", ["me", "sa"], "M", "m", "ESA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "O livro está na mesa."),
    _w("vela", ["ve", "la"], "V", "v", "ELA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A vela ilumina a mesa."),
    _w("nota", ["no", "ta"], "N", "n", "OTA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A nota está no caderno."),
    _w("roda", ["ro", "da"], "R", "r", "ODA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "A roda gira devagar."),
    _w("suco", ["su", "co"], "S", "s", "UCO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "O suco está no copo."),
    _w("tatu", ["ta", "tu"], "T", "t", "ATU", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "O tatu caminha na terra."),
    _w("bico", ["bi", "co"], "B", "b", "ICO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "O bico do pato é largo."),
    _w("cubo", ["cu", "bo"], "C", "k", "UBO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "O cubo tem seis faces."),
    _w("fita", ["fi", "ta"], "F", "f", "ITA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "A fita amarra o presente."),
    _w("luva", ["lu", "va"], "L", "l", "UVA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A luva aquece a mão."),
    _w("pena", ["pe", "na"], "P", "p", "ENA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A pena cai devagar."),
    _w("selo", ["se", "lo"], "S", "s", "ELO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "O selo cola na carta."),
    _w("tela", ["te", "la"], "T", "t", "ELA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A tela mostra o desenho."),
    _w("vila", ["vi", "la"], "V", "v", "ILA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "A vila fica no vale."),
    _w("copo", ["co", "po"], "C", "k", "OPO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "O copo tem suco."),
    _w("galo", ["ga", "lo"], "G", "g", "ALO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "O galo canta de manhã."),
    _w("lobo", ["lo", "bo"], "L", "l", "OBO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "O lobo caminha na neve."),
    _w("muro", ["mu", "ro"], "M", "m", "URO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "O muro cerca o jardim."),
    _w("pera", ["pe", "ra"], "P", "p", "ERA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A pera está madura."),
    _w("rede", ["re", "de"], "R", "r", "EDE", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A rede fica na varanda."),
    _w("soco", ["so", "co"], "S", "s", "OCO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "O soco não entra na brincadeira."),
    _w("bota", ["bo", "ta"], "B", "b", "OTA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A bota protege o pé."),
    _w("gelo", ["ge", "lo"], "G", "j", "ELO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "O gelo esfria o suco."),
    _w("ralo", ["ra", "lo"], "R", "r", "ALO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A água desce pelo ralo."),
    _w("sala", ["sa", "la"], "S", "s", "ALA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A sala está quieta."),
    _w("medo", ["me", "do"], "M", "m", "EDO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "O medo passa com calma."),
    _w("papo", ["pa", "po"], "P", "p", "APO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "O papo do sapo infla."),
    _w("topo", ["to", "po"], "T", "t", "OPO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "O topo da colina é alto."),
    _w("cena", ["ce", "na"], "C", "s", "ENA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A cena acontece na feira."),
    _w("cola", ["co", "la"], "C", "k", "OLA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A cola gruda o papel."),
    _w("solo", ["so", "lo"], "S", "s", "OLO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "O solo do vale é macio."),
    _w("uva", ["u", "va"], "U", "u", "UVA", 1, ["vogais", "letra_inicial", "silabas", "leitura_palavra", "rima"], "A uva está doce."),
    _w("asa", ["a", "sa"], "A", "a", "ASA", 1, ["vogais", "letra_inicial", "silabas", "leitura_palavra"], "A asa do pássaro se abre."),
    _w("pata", ["pa", "ta"], "P", "p", "ATA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A pata do pato é laranja."),
    _w("pico", ["pi", "co"], "P", "p", "ICO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "O pico da montanha é alto."),
    _w("cera", ["ce", "ra"], "C", "s", "ERA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A cera da vela é macia."),
    _w("sede", ["se", "de"], "S", "s", "EDE", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A sede passa com água."),
    _w("tampa", ["tam", "pa"], "T", "t", "AMPA", 2, ["letra_inicial", "silabas", "leitura_palavra"], "A tampa fecha a caixa."),
    _w("macaco", ["ma", "ca", "co"], "M", "m", "ACO", 2, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "O macaco come banana."),
    _w("cavalo", ["ca", "va", "lo"], "C", "k", "ALO", 2, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "O cavalo corre no campo."),
    _w("janela", ["ja", "ne", "la"], "J", "j", "ELA", 2, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "A janela está aberta."),
    _w("panela", ["pa", "ne", "la"], "P", "p", "ELA", 2, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "A panela está no fogão."),
    _w("pipoca", ["pi", "po", "ca"], "P", "p", "OCA", 2, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "A pipoca está quente."),
    _w("boneca", ["bo", "ne", "ca"], "B", "b", "ECA", 2, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "A boneca senta na cadeira."),
    _w("tomate", ["to", "ma", "te"], "T", "t", "ATE", 2, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "O tomate é vermelho."),
    _w("banana", ["ba", "na", "na"], "B", "b", "ANA", 2, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "A banana está madura."),
    _w("menino", ["me", "ni", "no"], "M", "m", "INO", 2, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "O menino lê um livro."),
    _w("menina", ["me", "ni", "na"], "M", "m", "INA", 2, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "A menina lê um livro."),
    _w("sapato", ["sa", "pa", "to"], "S", "s", "ATO", 2, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "O sapato está no chão."),
    _w("abelha", ["a", "be", "lha"], "A", "a", "ELHA", 2, ["vogais", "fonemas", "letra_inicial", "leitura_palavra"], "A abelha faz mel."),
    _w("avião", ["a", "vi", "ão"], "A", "a", "IAO", 2, ["vogais", "fonemas", "letra_inicial", "leitura_palavra"], "O avião voa alto."),
    _w("anel", ["a", "nel"], "A", "a", "EL", 2, ["vogais", "fonemas", "letra_inicial", "leitura_palavra"], "O anel brilha na mão."),
    _w("árvore", ["ár", "vo", "re"], "Á", "a", "ORE", 2, ["vogais", "fonemas", "letra_inicial", "leitura_palavra"], "A árvore dá sombra."),
    _w("abacaxi", ["a", "ba", "ca", "xi"], "A", "a", "AXI", 3, ["vogais", "fonemas", "letra_inicial", "leitura_palavra"], "O abacaxi é doce."),
    _w("elefante", ["e", "le", "fan", "te"], "E", "e", "ANTE", 3, ["vogais", "fonemas", "letra_inicial", "leitura_palavra"], "O elefante bebe água."),
    _w("estrela", ["es", "tre", "la"], "E", "e", "ELA", 3, ["vogais", "fonemas", "letra_inicial", "leitura_palavra"], "A estrela brilha no céu."),
    _w("escada", ["es", "ca", "da"], "E", "e", "ADA", 2, ["vogais", "fonemas", "letra_inicial", "leitura_palavra"], "A escada sobe à ponte."),
    _w("espelho", ["es", "pe", "lho"], "E", "e", "ELHO", 3, ["vogais", "fonemas", "letra_inicial", "leitura_palavra"], "O espelho mostra o rosto."),
    _w("escola", ["es", "co", "la"], "E", "e", "OLA", 2, ["vogais", "fonemas", "letra_inicial", "leitura_palavra"], "A escola abre cedo."),
    _w("igreja", ["i", "gre", "ja"], "I", "i", "EJA", 2, ["vogais", "fonemas", "letra_inicial", "leitura_palavra"], "A igreja fica na praça."),
    _w("ilha", ["i", "lha"], "I", "i", "ILHA", 2, ["vogais", "fonemas", "letra_inicial", "leitura_palavra"], "A ilha fica no mar."),
    _w("imã", ["i", "mã"], "I", "i", "A", 2, ["vogais", "fonemas", "letra_inicial", "leitura_palavra"], "O imã puxa o metal."),
    _w("ovo", ["o", "vo"], "O", "o", "OVO", 1, ["vogais", "fonemas", "letra_inicial", "silabas", "leitura_palavra"], "O ovo está no ninho."),
    _w("olho", ["o", "lho"], "O", "o", "OLHO", 1, ["vogais", "fonemas", "letra_inicial", "silabas", "leitura_palavra"], "O olho observa a letra."),
    _w("orelha", ["o", "re", "lha"], "O", "o", "ELHA", 2, ["vogais", "fonemas", "letra_inicial", "leitura_palavra"], "A orelha escuta o som."),
    _w("ônibus", ["ô", "ni", "bus"], "Ô", "o", "US", 3, ["vogais", "fonemas", "letra_inicial", "leitura_palavra"], "O ônibus para na escola."),
    _w("unha", ["u", "nha"], "U", "u", "UNHA", 1, ["vogais", "fonemas", "letra_inicial", "leitura_palavra"], "A unha está limpa."),
    _w("urso", ["ur", "so"], "U", "u", "URSO", 2, ["vogais", "fonemas", "letra_inicial", "leitura_palavra"], "O urso dorme na caverna."),
    _w("livro", ["li", "vro"], "L", "l", "IVRO", 2, ["letra_inicial", "silabas", "leitura_palavra"], "O livro está na mesa."),
    _w("leite", ["lei", "te"], "L", "l", "EITE", 2, ["letra_inicial", "silabas", "leitura_palavra"], "O gato bebe leite."),
    _w("água", ["á", "gua"], "Á", "a", "AGUA", 2, ["vogais", "fonemas", "letra_inicial", "leitura_palavra"], "Lave as mãos com água."),
    _w("campo", ["cam", "po"], "C", "k", "AMPO", 2, ["letra_inicial", "silabas", "leitura_palavra"], "A bola rola no campo."),
    _w("chave", ["cha", "ve"], "C", "ch", "AVE", 2, ["letra_inicial", "silabas", "leitura_palavra"], "A chave abre a porta."),
    _w("praia", ["prai", "a"], "P", "p", "AIA", 3, ["letra_inicial", "silabas", "leitura_palavra"], "A praia tem areia."),
    _w("brinco", ["brin", "co"], "B", "b", "INCO", 3, ["letra_inicial", "silabas", "leitura_palavra"], "O brinco é pequeno."),
    _w("flor", ["flor"], "F", "f", "OR", 3, ["letra_inicial", "leitura_palavra"], "A flor nasce no jardim."),
    _w("mãos", ["mãos"], "M", "m", "AOS", 3, ["letra_inicial", "leitura_palavra"], "Lave as mãos com água."),
    _w("ponte", ["pon", "te"], "P", "p", "ONTE", 2, ["letra_inicial", "silabas", "leitura_palavra"], "A ponte liga as trilhas."),
    _w("porta", ["por", "ta"], "P", "p", "ORTA", 2, ["letra_inicial", "silabas", "leitura_palavra"], "A porta da casa abre."),
    _w("fogo", ["fo", "go"], "F", "f", "OGO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "O fogo da vela é pequeno."),
    _w("cama", ["ca", "ma"], "C", "k", "AMA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "A cama está arrumada."),
    _w("sol", ["sol"], "S", "s", "OL", 3, ["letra_inicial", "leitura_palavra"], "O sol ilumina o vale."),
    _w("lua", ["lu", "a"], "L", "l", "UA", 1, ["letra_inicial", "silabas", "leitura_palavra"], "A lua aparece à noite."),
    _w("mar", ["mar"], "M", "m", "AR", 3, ["letra_inicial", "leitura_palavra"], "O mar está calmo."),
    _w("pão", ["pão"], "P", "p", "AO", 3, ["letra_inicial", "leitura_palavra"], "O pão está na mesa."),
    _w("mel", ["mel"], "M", "m", "EL", 3, ["letra_inicial", "leitura_palavra"], "A abelha faz mel."),
    _w("rio", ["ri", "o"], "R", "r", "IO", 1, ["letra_inicial", "silabas", "leitura_palavra"], "O pato nada no rio."),
    _w("ninho", ["ni", "nho"], "N", "n", "INHO", 2, ["letra_inicial", "silabas", "leitura_palavra"], "O ovo está no ninho."),
    _w("navio", ["na", "vi", "o"], "N", "n", "IO", 2, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "O navio cruza o mar."),
    _w("fada", ["fa", "da"], "F", "f", "ADA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "A fada cuida das flores."),
    _w("rato", ["ra", "to"], "R", "r", "ATO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "O rato come milho."),
    _w("mato", ["ma", "to"], "M", "m", "ATO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "O mato cresce no campo."),
    _w("moto", ["mo", "to"], "M", "m", "OTO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A moto anda na rua."),
    _w("boto", ["bo", "to"], "B", "b", "OTO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "O boto nada no rio."),
    _w("bala", ["ba", "la"], "B", "b", "ALA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A bala é doce."),
    _w("nabo", ["na", "bo"], "N", "n", "ABO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "O nabo cresce na terra."),
    _w("rabo", ["ra", "bo"], "R", "r", "ABO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "O rabo do gato balança."),
    _w("lama", ["la", "ma"], "L", "l", "AMA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A lama fica no chão."),
    _w("jaca", ["ja", "ca"], "J", "j", "ACA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A jaca é uma fruta grande."),
    _w("lado", ["la", "do"], "L", "l", "ADO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "O copo está ao lado."),
    _w("rena", ["re", "na"], "R", "r", "ENA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A rena tem chifres."),
    _w("gota", ["go", "ta"], "G", "g", "OTA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A gota cai da folha."),
    _w("nata", ["na", "ta"], "N", "n", "ATA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A nata fica no leite."),
    _w("capa", ["ca", "pa"], "C", "k", "APA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A capa cobre o livro."),
    _w("chuva", ["chu", "va"], "C", "ch", "UVA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A chuva molha o campo."),
    _w("rolo", ["ro", "lo"], "R", "r", "OLO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "O rolo de fita é redondo."),
    _w("jogo", ["jo", "go"], "J", "j", "OGO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "O jogo está na mesa."),
    _w("mola", ["mo", "la"], "M", "m", "OLA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A mola estica e volta."),
    _w("sino", ["si", "no"], "S", "s", "INO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "O sino toca na igreja."),
    _w("pino", ["pi", "no"], "P", "p", "INO", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "O pino segura o papel."),
    _w("fila", ["fi", "la"], "F", "f", "ILA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A fila está na escola."),
    _w("mula", ["mu", "la"], "M", "m", "ULA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "A mula caminha devagar."),
    _w("rosa", ["ro", "sa"], "R", "r", "OSA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "A rosa é uma flor."),
    _w("boia", ["boi", "a"], "B", "b", "OIA", 1, ["letra_inicial", "silabas", "leitura_palavra"], "A boia flutua na água."),
    _w("loja", ["lo", "ja"], "L", "l", "OJA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "A loja vende pão."),
    _w("milho", ["mi", "lho"], "M", "m", "ILHO", 1, ["letra_inicial", "silabas", "leitura_palavra"], "O milho está maduro."),
    _w("pilha", ["pi", "lha"], "P", "p", "ILHA", 1, ["letra_inicial", "silabas", "leitura_palavra", "rima"], "A pilha acende a lanterna."),
    _w("folha", ["fo", "lha"], "F", "f", "OLHA", 1, ["letra_inicial", "silabas", "leitura_palavra"], "A folha cai da árvore."),
    _w("banho", ["ba", "nho"], "B", "b", "ANHO", 1, ["letra_inicial", "silabas", "leitura_palavra"], "O banho usa água."),
    _w("sofá", ["so", "fá"], "S", "s", "OFA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "O sofá está na sala."),
    _w("boné", ["bo", "né"], "B", "b", "ONE", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "O boné cobre a cabeça."),
    _w("boca", ["bo", "ca"], "B", "b", "OCA", 1, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A boca fala a letra."),
    _w("peixe", ["pei", "xe"], "P", "p", "EIXE", 2, ["letra_inicial", "silabas", "leitura_palavra"], "O peixe nada no rio."),
    _w("coruja", ["co", "ru", "ja"], "C", "k", "UJA", 2, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "A coruja vê de noite."),
    _w("girafa", ["gi", "ra", "fa"], "G", "j", "AFA", 2, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "A girafa é alta."),
    _w("camisa", ["ca", "mi", "sa"], "C", "k", "ISA", 2, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "A camisa está limpa."),
    _w("canoa", ["ca", "no", "a"], "C", "k", "OA", 2, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "A canoa desce o rio."),
    _w("jacaré", ["ja", "ca", "ré"], "J", "j", "ARE", 2, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "O jacaré vive no rio."),
    _w("cenoura", ["ce", "nou", "ra"], "C", "s", "OURA", 2, ["letra_inicial", "silabas", "leitura_palavra"], "A cenoura é laranja."),
    _w("batata", ["ba", "ta", "ta"], "B", "b", "ATA", 2, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra", "rima"], "A batata está na panela."),
    _w("galinha", ["ga", "li", "nha"], "G", "g", "INHA", 2, ["letra_inicial", "silabas", "ordem_silabica", "leitura_palavra"], "A galinha põe um ovo."),
    _w("porco", ["por", "co"], "P", "p", "ORCO", 2, ["letra_inicial", "silabas", "leitura_palavra"], "O porco vive na fazenda."),
    _w("polvo", ["pol", "vo"], "P", "p", "OLVO", 2, ["letra_inicial", "silabas", "leitura_palavra"], "O polvo vive no mar."),
    _w("dente", ["den", "te"], "D", "d", "ENTE", 2, ["letra_inicial", "silabas", "leitura_palavra"], "O dente fica na boca."),
    _w("pedra", ["pe", "dra"], "P", "p", "EDRA", 2, ["letra_inicial", "silabas", "leitura_palavra"], "A pedra está no caminho."),
    _w("nuvem", ["nu", "vem"], "N", "n", "UVEM", 2, ["letra_inicial", "silabas", "leitura_palavra"], "A nuvem cobre o sol."),
]

WORD_BY_ID = {item["id"]: item for item in WORDS}

RHYME_PAIRS = (
    ("pato", "gato"),
    ("mala", "sala"),
    ("bola", "cola"),
    ("vela", "tela"),
    ("dedo", "medo"),
    ("sapo", "papo"),
    ("faca", "vaca"),
    ("galo", "ralo"),
    ("pena", "cena"),
    ("selo", "gelo"),
    ("nota", "bota"),
    ("lata", "pata"),
    ("luva", "uva"),
    ("bico", "pico"),
    ("pera", "cera"),
    ("dado", "lado"),
    ("rede", "sede"),
    ("rato", "mato"),
    ("nabo", "rabo"),
    ("sino", "pino"),
    ("pilha", "ilha"),
    ("bola", "mola"),
    ("luva", "chuva"),
    ("pena", "rena"),
    ("faca", "jaca"),
    ("lata", "nata"),
)

SENTENCES = [
    {"id": "s01", "tiles": ["O", "GATO", "BEBE", "LEITE"], "blank": "GATO", "distractors": ["PATO", "SAPO", "BOLA"], "image": "gato", "spoken": "O gato bebe leite."},
    {"id": "s02", "tiles": ["A", "BOLA", "ROLA", "NO", "CAMPO"], "blank": "BOLA", "distractors": ["MALA", "CASA", "VELA"], "image": "bola", "spoken": "A bola rola no campo."},
    {"id": "s03", "tiles": ["LAVE", "AS", "MÃOS", "COM", "ÁGUA"], "blank": "MÃOS", "distractors": ["PÃO", "MEL", "SOL"], "image": "mãos", "spoken": "Lave as mãos com água."},
    {"id": "s04", "tiles": ["O", "ÔNIBUS", "PARA", "NA", "ESCOLA"], "blank": "ÔNIBUS", "distractors": ["GATO", "BOLO", "SAPO"], "image": "ônibus", "spoken": "O ônibus para na escola."},
    {"id": "s05", "tiles": ["A", "MENINA", "LÊ", "UM", "LIVRO"], "blank": "LIVRO", "distractors": ["BOLO", "SAPO", "MAPA"], "image": "livro", "spoken": "A menina lê um livro."},
    {"id": "s06", "tiles": ["O", "SAPO", "PULA", "NO", "RIO"], "blank": "SAPO", "distractors": ["GATO", "GALO", "DADO"], "image": "sapo", "spoken": "O sapo pula no rio."},
    {"id": "s07", "tiles": ["O", "MENINO", "COME", "BOLO"], "blank": "BOLO", "distractors": ["SUCO", "PÃO", "MEL"], "image": "bolo", "spoken": "O menino come bolo."},
    {"id": "s08", "tiles": ["A", "CASA", "TEM", "UMA", "PORTA"], "blank": "CASA", "distractors": ["BOLA", "VACA", "PIPA"], "image": "casa", "spoken": "A casa tem uma porta."},
    {"id": "s09", "tiles": ["A", "VACA", "BEBE", "ÁGUA"], "blank": "VACA", "distractors": ["FOCA", "PATO", "LOBO"], "image": "vaca", "spoken": "A vaca bebe água."},
    {"id": "s10", "tiles": ["O", "PATO", "NADA", "NO", "RIO"], "blank": "PATO", "distractors": ["GATO", "SAPO", "TATU"], "image": "pato", "spoken": "O pato nada no rio."},
    {"id": "s11", "tiles": ["A", "PIPA", "SOBE", "NO", "CÉU"], "blank": "PIPA", "distractors": ["BOLA", "FLOR", "LUA"], "image": "pipa", "spoken": "A pipa sobe no céu."},
    {"id": "s12", "tiles": ["O", "MACACO", "COME", "BANANA"], "blank": "MACACO", "distractors": ["TATU", "PATO", "LOBO"], "image": "macaco", "spoken": "O macaco come banana."},
    {"id": "s13", "tiles": ["A", "JANELA", "ESTÁ", "ABERTA"], "blank": "JANELA", "distractors": ["VACA", "LUA", "UVA"], "image": "janela", "spoken": "A janela está aberta."},
    {"id": "s14", "tiles": ["O", "CAVALO", "CORRE", "NO", "CAMPO"], "blank": "CAVALO", "distractors": ["GATO", "LOBO", "TATU"], "image": "cavalo", "spoken": "O cavalo corre no campo."},
    {"id": "s15", "tiles": ["A", "PIPOCA", "ESTÁ", "QUENTE"], "blank": "PIPOCA", "distractors": ["PANELA", "BANANA", "BOLA"], "image": "pipoca", "spoken": "A pipoca está quente."},
    {"id": "s16", "tiles": ["O", "TOMATE", "É", "VERMELHO"], "blank": "TOMATE", "distractors": ["BANANA", "UVA", "MEL"], "image": "tomate", "spoken": "O tomate é vermelho."},
    {"id": "s17", "tiles": ["A", "ESTRELA", "BRILHA", "NO", "CÉU"], "blank": "ESTRELA", "distractors": ["LUA", "SOL", "FLOR"], "image": "estrela", "spoken": "A estrela brilha no céu."},
    {"id": "s18", "tiles": ["O", "URSO", "DORME", "NA", "CAMA"], "blank": "URSO", "distractors": ["GATO", "LOBO", "FOCA"], "image": "urso", "spoken": "O urso dorme na cama."},
    {"id": "s19", "tiles": ["A", "ABELHA", "FAZ", "MEL"], "blank": "ABELHA", "distractors": ["VACA", "FOCA", "GIRAFA"], "image": "abelha", "spoken": "A abelha faz mel."},
    {"id": "s20", "tiles": ["O", "AVIÃO", "VOA", "ALTO"], "blank": "AVIÃO", "distractors": ["NAVIO", "ÔNIBUS", "PIPA"], "image": "avião", "spoken": "O avião voa alto."},
    {"id": "s21", "tiles": ["O", "LIVRO", "ESTÁ", "NA", "MESA"], "blank": "LIVRO", "distractors": ["BOLO", "SAPO", "PATO"], "image": "livro", "spoken": "O livro está na mesa."},
    {"id": "s22", "tiles": ["A", "ESCOLA", "ABRE", "CEDO"], "blank": "ESCOLA", "distractors": ["CASA", "VILA", "PONTE"], "image": "escola", "spoken": "A escola abre cedo."},
    {"id": "s23", "tiles": ["O", "GALO", "CANTA", "DE", "MANHÃ"], "blank": "GALO", "distractors": ["PATO", "LOBO", "SAPO"], "image": "galo", "spoken": "O galo canta de manhã."},
    {"id": "s24", "tiles": ["A", "FLOR", "NASCE", "NO", "CAMPO"], "blank": "FLOR", "distractors": ["ÁRVORE", "BOLA", "CASA"], "image": "flor", "spoken": "A flor nasce no campo."},
    {"id": "s25", "tiles": ["O", "SUCO", "ESTÁ", "NO", "COPO"], "blank": "SUCO", "distractors": ["BOLO", "SAPO", "DADO"], "image": "suco", "spoken": "O suco está no copo."},
    {"id": "s26", "tiles": ["A", "MALA", "ESTÁ", "NA", "PORTA"], "blank": "MALA", "distractors": ["BOLA", "CAMA", "VELA"], "image": "mala", "spoken": "A mala está na porta."},
    {"id": "s27", "tiles": ["ESTE", "MAPA", "MOSTRA", "O", "VALE"], "blank": "MAPA", "distractors": ["LIVRO", "SELO", "DADO"], "image": "mapa", "spoken": "Este mapa mostra o vale."},
    {"id": "s28", "tiles": ["A", "CHAVE", "ABRE", "ESTA", "PORTA"], "blank": "CHAVE", "distractors": ["FACA", "LUPA", "VELA"], "image": "chave", "spoken": "A chave abre esta porta."},
    {"id": "s29", "tiles": ["O", "NAVIO", "CRUZA", "ESTE", "MAR"], "blank": "NAVIO", "distractors": ["AVIÃO", "ÔNIBUS", "PATO"], "image": "navio", "spoken": "O navio cruza este mar."},
    {"id": "s30", "tiles": ["A", "FADA", "CUIDA", "DA", "FLOR"], "blank": "FADA", "distractors": ["ABELHA", "MENINA", "VACA"], "image": "fada", "spoken": "A fada cuida da flor."},
    {"id": "s31", "tiles": ["O", "RATO", "COME", "MILHO"], "blank": "RATO", "distractors": ["GATO", "PATO", "BOLO"], "image": "rato", "spoken": "O rato come milho."},
    {"id": "s32", "tiles": ["A", "CHUVA", "MOLHA", "O", "CAMPO"], "blank": "CHUVA", "distractors": ["BOLA", "FLOR", "CASA"], "image": "chuva", "spoken": "A chuva molha o campo."},
    {"id": "s33", "tiles": ["A", "GIRAFA", "É", "ALTA"], "blank": "GIRAFA", "distractors": ["VACA", "FOCA", "PATO"], "image": "girafa", "spoken": "A girafa é alta."},
    {"id": "s34", "tiles": ["O", "PEIXE", "NADA", "NO", "RIO"], "blank": "PEIXE", "distractors": ["PATO", "SAPO", "NAVIO"], "image": "peixe", "spoken": "O peixe nada no rio."},
    {"id": "s35", "tiles": ["A", "CORUJA", "VÊ", "DE", "NOITE"], "blank": "CORUJA", "distractors": ["GALO", "PATO", "FADA"], "image": "coruja", "spoken": "A coruja vê de noite."},
    {"id": "s36", "tiles": ["O", "JACARÉ", "VIVE", "NO", "RIO"], "blank": "JACARÉ", "distractors": ["SAPO", "PATO", "NAVIO"], "image": "jacaré", "spoken": "O jacaré vive no rio."},
    {"id": "s37", "tiles": ["A", "GALINHA", "PÕE", "UM", "OVO"], "blank": "GALINHA", "distractors": ["VACA", "PATO", "GATO"], "image": "galinha", "spoken": "A galinha põe um ovo."},
    {"id": "s38", "tiles": ["A", "ROSA", "É", "UMA", "FLOR"], "blank": "ROSA", "distractors": ["UVA", "PERA", "BOLA"], "image": "rosa", "spoken": "A rosa é uma flor."},
]

SYLLABLE_FAMILIES = {
    "B": ["BA", "BE", "BI", "BO", "BU"],
    "C": ["CA", "CE", "CI", "CO", "CU"],
    "D": ["DA", "DE", "DI", "DO", "DU"],
    "F": ["FA", "FE", "FI", "FO", "FU"],
    "G": ["GA", "GE", "GI", "GO", "GU"],
    "L": ["LA", "LE", "LI", "LO", "LU"],
    "M": ["MA", "ME", "MI", "MO", "MU"],
    "N": ["NA", "NE", "NI", "NO", "NU"],
    "P": ["PA", "PE", "PI", "PO", "PU"],
    "R": ["RA", "RE", "RI", "RO", "RU"],
    "S": ["SA", "SE", "SI", "SO", "SU"],
    "T": ["TA", "TE", "TI", "TO", "TU"],
    "V": ["VA", "VE", "VI", "VO", "VU"],
}

REQUIRED_WORD_FIELDS = (
    "id", "word", "upper", "lower", "syllables", "initial", "phoneme",
    "rhyme", "icon", "level", "skills", "example", "spoken",
)


def load_rules() -> dict:
    with RULES_PATH.open(encoding="utf-8") as handle:
        return json.load(handle)


def mouth_for(phoneme: str) -> str:
    return MOUTH.get(phoneme, "OPEN_WIDE")


def say_letter(letter: str) -> str:
    """Nome da letra em português, com a vogal aberta."""
    plain = VOWEL_PLAIN.get(str(letter).upper(), str(letter).upper())
    return LETTER_NAME.get(plain, str(letter).lower())


# Sílabas que soam igual: nunca aparecem juntas como opções.
HOMOPHONE_SYLLABLES = {"CE": "SE", "SE": "CE", "CI": "SI", "SI": "CI", "GE": "JE", "JE": "GE", "GI": "JI", "JI": "GI"}
# Antes de E/I, C e S (e G e J) têm o mesmo som.
_SOFT_PAIRS = ({"C", "S"}, {"G", "J"})


def confusable_letters(upper: str) -> set[str]:
    """Letras que fariam a palavra soar igual no começo (CEna/SEna, GElo/JElo)."""
    if len(upper) < 2 or upper[1] not in "EIÉÊÍ":
        return set()
    for pair in _SOFT_PAIRS:
        if upper[0] in pair:
            return pair - {upper[0]}
    return set()


def starts_like(upper: str, letter: str) -> bool:
    """A palavra começa com outra letra mas com o som da letra pedida."""
    return letter in confusable_letters(upper)


def say_syllable(text: str) -> str:
    """Abre a vogal da sílaba. 'do' vira 'dó', senão o sintetizador fala 'du'."""
    return str(text).translate(_OPEN_VOWEL).lower()


def words_for_level(max_level: int) -> list[dict]:
    return [item for item in WORDS if item["level"] <= max_level]


def validate_content(icon_keys: set[str] | None = None) -> list[str]:
    """Aponta duplicatas, metadados ausentes e referências impossíveis."""
    errors: list[str] = []
    ids = [item["id"] for item in WORDS]
    if len(ids) != len(set(ids)):
        errors.append("Há identificadores de palavras duplicados.")
    seen_words = set()
    for item in WORDS:
        for field in REQUIRED_WORD_FIELDS:
            value = item.get(field)
            if value is None or value == "" or value == []:
                errors.append(f"{item.get('id', '?')} sem {field}.")
        if item["id"] in seen_words:
            errors.append(f"Palavra repetida: {item['id']}.")
        seen_words.add(item["id"])
        if "".join(item["syllables"]).casefold() != item["word"].casefold():
            errors.append(f"Separação silábica inválida em {item['id']}.")
        if item["upper"] != item["word"].upper() or item["lower"] != item["word"].lower():
            errors.append(f"Caixa divergente em {item['id']}.")
        if item["initial"] != item["word"][0].upper():
            errors.append(f"Letra inicial divergente em {item['id']}.")
        if icon_keys is not None and item["icon"] not in icon_keys:
            from graphics.icons import icon_file

            if not icon_file(item["icon"]).exists():
                errors.append(f"Ícone ausente para {item['id']}.")
    if len(WORDS) < 60:
        errors.append("O banco precisa de pelo menos 60 palavras.")
    if len(SENTENCES) < 25:
        errors.append("O banco precisa de pelo menos 25 frases.")
    sentence_ids = [item["id"] for item in SENTENCES]
    if len(sentence_ids) != len(set(sentence_ids)):
        errors.append("Há frases duplicadas.")
    for sentence in SENTENCES:
        tiles = sentence["tiles"]
        if sentence["blank"] not in tiles:
            errors.append(f"Lacuna inválida em {sentence['id']}.")
        if len(tiles) != len(set(tiles)):
            errors.append(f"Palavras repetidas na frase {sentence['id']}.")
        image = sentence["image"].casefold()
        if image not in WORD_BY_ID:
            errors.append(f"Imagem inexistente na frase {sentence['id']}.")
        for distractor in sentence["distractors"]:
            if distractor in tiles:
                errors.append(f"Distrator ambíguo em {sentence['id']}: {distractor}.")
        if image in WORD_BY_ID and sentence["blank"] != WORD_BY_ID[image]["upper"]:
            errors.append(f"Lacuna de {sentence['id']} não é a palavra da figura.")
    for left, right in RHYME_PAIRS:
        if left not in WORD_BY_ID or right not in WORD_BY_ID:
            errors.append(f"Par de rima incompleto: {left}/{right}.")
            continue
        if WORD_BY_ID[left]["rhyme"] != WORD_BY_ID[right]["rhyme"]:
            errors.append(f"Rima não confere: {left}/{right}.")
        if left == right:
            errors.append("Rima com a mesma palavra.")
    for letter, family in SYLLABLE_FAMILIES.items():
        if len(family) != 5:
            errors.append(f"Família silábica incompleta: {letter}.")
        for syllable in family:
            if not syllable.startswith(letter):
                errors.append(f"Sílaba fora da família {letter}: {syllable}.")
    return errors


def export_content(directory: Path | None = None) -> Path:
    target = directory or (ROOT / "content")
    target.mkdir(parents=True, exist_ok=True)
    word_path = target / "word_bank.json"
    payload = {"words": WORDS, "rhymes": [list(pair) for pair in RHYME_PAIRS], "sentences": SENTENCES}
    word_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return word_path
