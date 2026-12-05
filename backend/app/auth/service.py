class AuthError(ValueError):
    def __init__(self, code, fields=()):
        self.code = code
        self.fields = list(fields)
        super().__init__(code)


class Repository:
    def create_session(self, *args, **kwargs):
        raise NotImplementedError


class AuthService:
    def __init__(self, engine, clock=None, token_factory=None):
        self.engine = engine
        self.clock = clock
        self.token_factory = token_factory
        self.repository = Repository()

    def register(self, email, password, previous_token=None):
        raise NotImplementedError("T-005 register")

    def login(self, email, password, previous_token=None):
        raise NotImplementedError("T-005 login")

    def current(self, token):
        raise NotImplementedError("T-005 session")

    def logout(self, token):
        raise NotImplementedError("T-005 logout")
