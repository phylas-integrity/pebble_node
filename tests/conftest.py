import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def pytest_configure(config):
    config.addinivalue_line("markers", "slow: consistency tests that take more than a few seconds (acceptance tests are the others; run `-m \"not slow\"` for the fast path)")
