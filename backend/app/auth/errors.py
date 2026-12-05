class AuthError(ValueError):
    def __init__(self, code: str, fields=()):
        self.code = code
        self.fields = list(fields)
        super().__init__(code)
