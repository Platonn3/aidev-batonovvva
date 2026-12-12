"""Contract errors shared by trips, invitations and events."""


class TripError(Exception):
    def __init__(self, code, fields=None):
        self.code = code
        self.fields = fields or {}
        super().__init__(code)
