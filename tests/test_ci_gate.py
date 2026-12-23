import pytest


def test_ci_gate_validation():
    """Deliberately fail to verify required CI enforcement."""
    pytest.fail("Intentional failure for CI gate validation")
