"""Which tokens does the verifier accept? Eight cases, offline. Runs offline.

Tokens are signed with a throw-away local key and checked by the same CognitoVerifier that the
real API uses. A real Cognito pool would differ only in where the public key comes from.
"""
import time

import jwt

from aie.devauth import CLIENT_ID, POOL_ID, REGION, DevIssuer
from aie.jwt_auth import AuthError, issuer_for

issuer = DevIssuer()
verifier = issuer.verifier()
good = issuer.mint("dana")
claims = jwt.decode(good, options={"verify_signature": False})
other = DevIssuer()                                         # a second key: a forger


def forge(**changes):
    body = {**claims, **changes}
    body = {k: v for k, v in body.items() if v is not None}
    return jwt.encode(body, issuer.key, algorithm="RS256", headers={"kid": "dev-key-1"})


cases = {
    "good token": good,
    "expired ten minutes ago": forge(exp=int(time.time()) - 600),
    "ID token instead of access token": forge(token_use="id"),
    "issued for another app client": forge(client_id="someone-else"),
    "issuer is another pool": forge(iss=issuer_for(REGION, POOL_ID + "x")),
    "no subject (sub)": forge(sub=None),
    "signed with a different key": other.mint("dana"),
    "HS256 token using a public value as secret": jwt.encode(
        claims, issuer.jwk["n"], algorithm="HS256", headers={"kid": "dev-key-1"}),
}
print(f"app client {CLIENT_ID!r}, pool {POOL_ID!r}\n")
for name, token in cases.items():
    try:
        verifier.verify(token)
        verdict = "ACCEPTED"
    except AuthError as exc:
        verdict = f"refused: {exc}"
    print(f"{name:<46} {verdict}")
