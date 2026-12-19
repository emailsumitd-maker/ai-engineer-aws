"""Verify Amazon Cognito user-pool access tokens (RS256 JWTs) with the public keys.

Steps (from the Cognito developer guide, "Verifying a JSON web token"):
  1. the token's header names a key id (`kid`); find that key in the pool's JWKS;
  2. check the RS256 signature and that `exp` is in the future;
  3. `iss` must be https://cognito-idp.<region>.amazonaws.com/<userPoolId>;
  4. an ACCESS token must have token_use == "access" and client_id == your app client id.
Keys are cached and re-fetched when an unknown `kid` appears (Cognito rotates keys), but never
more than once every `min_refresh` seconds, so a flood of junk tokens cannot make you hammer
Cognito. A valid signature does not tell you the user was disabled a minute ago: keep access
tokens short-lived.
"""
import json
import time
import urllib.request

import jwt                                   # PyJWT (needs `cryptography` for RS256)


class AuthError(Exception):
    """The token is not acceptable. The text is for logs, never for the caller."""


def issuer_for(region: str, pool_id: str) -> str:
    return f"https://cognito-idp.{region}.amazonaws.com/{pool_id}"


def http_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=10) as response:           # noqa: S310
        return json.loads(response.read())


class JwksCache:
    def __init__(self, url: str, fetch=http_json, ttl: float = 3600, min_refresh: float = 30,
                 now=time.monotonic):
        self.url, self.fetch, self.now = url, fetch, now
        self.ttl, self.min_refresh = ttl, min_refresh
        self.keys: dict = {}
        self.loaded_at = None
        self.fetches = 0

    def _refresh(self) -> None:
        self.keys = {k["kid"]: k for k in self.fetch(self.url).get("keys", []) if "kid" in k}
        self.loaded_at = self.now()
        self.fetches += 1

    # [snip:keyfor]
    def key_for(self, kid: str):
        """The public key for `kid`, or None. Re-fetches when stale or when `kid` is unknown."""
        age = None if self.loaded_at is None else self.now() - self.loaded_at
        stale = age is None or age > self.ttl
        unknown = kid not in self.keys
        if stale or (unknown and age >= self.min_refresh):
            self._refresh()
        jwk = self.keys.get(kid)
        return jwt.algorithms.RSAAlgorithm.from_jwk(json.dumps(jwk)) if jwk else None
    # [/snip]


class CognitoVerifier:
    def __init__(self, region: str, pool_id: str, client_id: str, fetch=http_json,
                 leeway: int = 30, now=time.time):
        self.issuer = issuer_for(region, pool_id)
        self.client_id = client_id
        self.leeway, self.now = leeway, now
        self.keys = JwksCache(f"{self.issuer}/.well-known/jwks.json", fetch)

    # [snip:verify]
    def verify(self, token: str) -> dict:
        try:
            header = jwt.get_unverified_header(token)
        except jwt.PyJWTError:
            raise AuthError("not a JWT")
        if header.get("alg") != "RS256":                    # refuse "none" and HS256 tricks
            raise AuthError(f"algorithm {header.get('alg')!r} not allowed")
        kid = header.get("kid")
        key = self.keys.key_for(kid) if kid else None
        if key is None:
            raise AuthError("unknown signing key")
        try:
            claims = jwt.decode(token, key, algorithms=["RS256"], issuer=self.issuer,
                                leeway=self.leeway,
                                options={"require": ["exp", "iss", "sub"], "verify_aud": False})
        except jwt.ExpiredSignatureError:
            raise AuthError("token expired")
        except jwt.PyJWTError as exc:
            raise AuthError(f"{type(exc).__name__}")
        if claims.get("token_use") != "access":
            raise AuthError("not an access token")
        if claims.get("client_id") != self.client_id:
            raise AuthError("token was issued for another app client")
        return claims
    # [/snip]
