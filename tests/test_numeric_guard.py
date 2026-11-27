from src.numeric_guard import block_or_rewrite, extract_numbers, numeric_guard


def test_extract_numbers() -> None:
    assert extract_numbers("Fee is INR 52,000 and deposit 12000.5") == {"52000", "12000.5"}


def test_guard_passes_when_subset() -> None:
    assert numeric_guard("The fee is INR 52000.", ["Tuition fee INR 52000 per year."]) is True


def test_guard_blocks_unsupported_number() -> None:
    assert numeric_guard("The fee is INR 999999.", ["Tuition fee INR 52000 per year."]) is False


def test_guard_ignores_no_numbers() -> None:
    assert numeric_guard("No numeric claim here.", ["Anything 123"]) is True


def test_guard_normalises_commas() -> None:
    assert numeric_guard("Fee is INR 1,00,000.", ["Fee is INR 100000."]) is True


def test_guard_blocks_number_from_other_session() -> None:
    assert numeric_guard("Fee is INR 45000.", ["Session 2026-27 fee is INR 52000."]) is False


def test_block_or_rewrite_returns_safe_refusal() -> None:
    out = block_or_rewrite("Fee is INR 999999.", ["Fee is INR 52000."])
    assert "could not verify" in out.lower()
