import pytest

from atajo import ErrorAtajo
from atajo.texto import a_un_error, buscar, normalizar

JUEGOS = [{"juego": n} for n in ["Pokémon Red and Blue", "Doom", "Doom II", "Fallout 4", "Mega Man 2", "Mega Man X",
                                 "The Elder Scrolls V: Skyrim", "Pac-Man", "Ms. Pac-Man"]]


def nombres(consulta):
    return [j["juego"] for j in buscar(JUEGOS, consulta)]


def test_normaliza_tildes_signos_y_romanos():
    assert normalizar("  POKÉMON: Red & Blue II ") == "pokemon red blue 2"


@pytest.mark.parametrize("a,b,esperado", [("doom", "doom", True), ("dom", "doom", True), ("dooom", "doom", True),
                                          ("domo", "doom", True), ("boom", "doom", True), ("bom", "doom", False)])
def test_un_error_de_tecla(a, b, esperado):
    assert a_un_error(a, b) is esperado


@pytest.mark.parametrize("consulta,esperado", [
    ("pokemon red and blue", ["Pokémon Red and Blue"]), ("DOOM", ["Doom"]), ("doom 2", ["Doom II"]),
    ("fallot 4", ["Fallout 4"]), ("fallout 3", []), ("mega man 3", []), ("mega man", ["Mega Man 2", "Mega Man X"]),
    ("skyrim", ["The Elder Scrolls V: Skyrim"]), ("pacman", ["Pac-Man"]), ("zz", []),
])
def test_busca(consulta, esperado):
    assert nombres(consulta) == esperado


@pytest.mark.parametrize("mala", ["", "  ", "¿?", None, 3])
def test_consulta_vacia(mala):
    with pytest.raises(ErrorAtajo, match="nombre de un juego"):
        buscar(JUEGOS, mala)


HOMONIMOS = [{"juego": n} for n in ["God of War (2005)", "God of War (2018)", "God of War II"]]


@pytest.mark.parametrize("consulta,esperado", [
    ("god of war", ["God of War (2005)", "God of War (2018)"]), ("God of War (2005)", ["God of War (2005)"]),
    ("god of war 2018", ["God of War (2018)"]), ("god of wat", ["God of War (2005)", "God of War (2018)"]),
    ("god of war 2", ["God of War II"]),
])
def test_busca_homonimos(consulta, esperado):
    assert [j["juego"] for j in buscar(HOMONIMOS, consulta)] == esperado


def test_un_texto_de_tres_letras_no_tolera_errores():
    assert nombres("dom") == []
