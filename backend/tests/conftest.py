"""Load the semantic layer once for all tests when its model files are present (inside Docker they are).
Without them the tests still run, with keywords only."""
from app import semantic


def pytest_sessionstart(session):
    semantic.load()
