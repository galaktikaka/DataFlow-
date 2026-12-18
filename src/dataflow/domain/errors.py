"""Errors shared by application use cases and HTTP adapters."""


class DataFlowError(Exception):
    code = "operation_failed"


class InvalidInput(DataFlowError):
    code = "invalid_input"


class NotFound(DataFlowError):
    code = "not_found"


class Conflict(DataFlowError):
    code = "conflict"


class Unauthenticated(DataFlowError):
    code = "unauthenticated"


class Forbidden(DataFlowError):
    code = "forbidden"


class Unavailable(DataFlowError):
    code = "unavailable"
