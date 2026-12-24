import pytest

from experiments.stats import rate, wilson


@pytest.mark.parametrize("k, n, low, high", [
    (0, 10, 0.0, 0.277533), (10, 10, 0.722467, 1.0), (5, 10, 0.236593, 0.763407),
    (1, 100, 0.001767, 0.054486)])
def test_wilson_known_values(k, n, low, high):
    assert wilson(k, n) == (pytest.approx(low, abs=1e-6), pytest.approx(high, abs=1e-6))


def test_wilson_edges():
    assert wilson(0, 0) is None
    assert rate(0, 0)["rate"] is None
    with pytest.raises(ValueError):
        wilson(3, 2)
