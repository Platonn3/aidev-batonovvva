from contextlib import contextmanager
from app.auth.passwords import Passwords


def test_hash_and_verify_execute_inside_capacity_limit():
    state = {"inside": False, "calls": 0}

    @contextmanager
    def limited():
        assert not state["inside"]
        state["inside"] = True
        state["calls"] += 1
        try:
            yield
        finally:
            state["inside"] = False

    class Hasher:
        def hash(self, password):
            assert state["inside"] and password == "Example9!"
            return "encoded"

        def verify(self, hashed, password):
            assert state["inside"] and (hashed, password) == ("encoded", "Example9!")
            return True

    class Limiter:
        def __enter__(self):
            self.context = limited()
            return self.context.__enter__()

        def __exit__(self, *args):
            return self.context.__exit__(*args)

    passwords = Passwords(hasher=Hasher(), limiter=Limiter())
    assert passwords.hash("Example9!") == "encoded"
    assert passwords.verify("encoded", "Example9!") is True
    assert state == {"inside": False, "calls": 2}
