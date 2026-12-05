"""Bound expensive work without reducing Argon2id parameters."""

from threading import BoundedSemaphore

from argon2 import PasswordHasher


class Passwords:
    def __init__(self, hasher=None, limiter=None):
        self.hasher = hasher or PasswordHasher(time_cost=3, memory_cost=65536, parallelism=4)
        self.limiter = limiter if limiter is not None else BoundedSemaphore(4)

    def hash(self, password):
        with self.limiter:
            return self.hasher.hash(password)

    def verify(self, hashed, password):
        with self.limiter:
            return self.hasher.verify(hashed, password)
