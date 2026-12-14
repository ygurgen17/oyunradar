import pytest

from oyunradar_core.domain.normalization import normalize_title


@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("The Witcher® 3: Wild Hunt", "The Witcher 3 - Wild Hunt"),
        ("Grand Theft Auto V", "Grand Theft Auto 5"),
        ("DARK SOULS™ III", "Dark Souls 3"),
        ("Pokémon", "Pokemon"),
        ("Assassin's Creed® II", "Assassins Creed 2"),
        ("Ori and the Blind Forest", "Ori & the Blind Forest"),
        ("İstanbul Kıyamet", "istanbul kiyamet"),
    ],
)
def test_same_game_variants_normalize_equal(a: str, b: str) -> None:
    assert normalize_title(a) == normalize_title(b)


def test_editions_are_not_collapsed() -> None:
    assert normalize_title("Cyberpunk 2077") != normalize_title("Cyberpunk 2077 Ultimate Edition")


@pytest.mark.parametrize("title", ["Mega Man X", "I Am Bread"])
def test_single_letter_roman_numerals_kept(title: str) -> None:
    assert normalize_title(title) == title.lower()


def test_empty_result_rejected() -> None:
    with pytest.raises(ValueError):
        normalize_title("™ — ®")
