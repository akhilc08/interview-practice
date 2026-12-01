def pytest_addoption(parser):
    parser.addoption("--impl", default="starter", help="package to test: starter (part 1) or buggy (part 2)")
