def validate_test_database(test_url: str, dev_url: str) -> str:
    raise NotImplementedError("T-004 test database isolation")


def migrate(url: str, revision: str) -> None:
    raise NotImplementedError("T-004 migrations")
