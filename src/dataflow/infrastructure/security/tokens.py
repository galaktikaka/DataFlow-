"""Signed JWT access and refresh tokens."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import jwt

from dataflow.domain.errors import Unauthenticated, Unavailable
from dataflow.domain.identity import IssuedTokens, RefreshClaims, TokenPair
from dataflow.infrastructure.settings import Settings


class JwtTokens:
    def __init__(self, settings: Settings) -> None:
        secret = settings.jwt_secret
        if secret is None or len(secret.get_secret_value()) < 32:
            raise Unavailable("JWT signing is not configured")
        self.secret = secret.get_secret_value()
        self.issuer = settings.jwt_issuer
        self.access_seconds = settings.access_token_minutes * 60
        self.refresh_days = settings.refresh_token_days

    def issue(self, user_id: UUID, family_id: UUID, token_id: UUID) -> IssuedTokens:
        now = datetime.now(UTC)
        expires = now + timedelta(days=self.refresh_days)
        common = {"sub": str(user_id), "iss": self.issuer, "iat": now}
        access = jwt.encode(
            {
                **common,
                "type": "access",
                "jti": str(uuid4()),
                "exp": now + timedelta(seconds=self.access_seconds),
            },
            self.secret,
            algorithm="HS256",
        )
        refresh = jwt.encode(
            {
                **common,
                "type": "refresh",
                "jti": str(token_id),
                "family": str(family_id),
                "exp": expires,
            },
            self.secret,
            algorithm="HS256",
        )
        return IssuedTokens(TokenPair(access, refresh, self.access_seconds), expires)

    def _decode(self, token: str, kind: str) -> dict[str, object]:
        try:
            claims = jwt.decode(
                token,
                self.secret,
                algorithms=["HS256"],
                issuer=self.issuer,
                options={"require": ["sub", "iss", "iat", "exp", "type", "jti"]},
            )
            if claims["type"] != kind:
                raise ValueError("Wrong token type")
            return dict(claims)
        except (jwt.PyJWTError, ValueError, TypeError, KeyError) as exc:
            raise Unauthenticated("Invalid token") from exc

    def refresh_claims(self, token: str) -> RefreshClaims:
        claims = self._decode(token, "refresh")
        try:
            return RefreshClaims(
                UUID(str(claims["sub"])), UUID(str(claims["family"])), UUID(str(claims["jti"]))
            )
        except (ValueError, KeyError) as exc:
            raise Unauthenticated("Invalid token") from exc

    def access_subject(self, token: str) -> UUID:
        claims = self._decode(token, "access")
        try:
            return UUID(str(claims["sub"]))
        except (ValueError, KeyError) as exc:
            raise Unauthenticated("Invalid token") from exc
