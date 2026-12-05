class Passwords:
    def __init__(self, hasher=None, limiter=None):
        self.hasher = hasher
        self.limiter = limiter

    def hash(self, password):
        raise NotImplementedError("bounded password hashing")

    def verify(self, hashed, password):
        raise NotImplementedError("bounded password verification")
