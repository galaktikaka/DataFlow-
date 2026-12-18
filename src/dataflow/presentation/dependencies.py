"""Composition of application services for HTTP requests."""

from dataflow.application.authentication import Authentication
from dataflow.infrastructure.persistence.identity import identity_transaction
from dataflow.infrastructure.security.passwords import ArgonPasswords
from dataflow.infrastructure.security.tokens import JwtTokens
from dataflow.infrastructure.settings import get_settings


def authentication() -> Authentication:
    return Authentication(identity_transaction, ArgonPasswords(), JwtTokens(get_settings()))
