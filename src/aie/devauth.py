"""A pretend Cognito for your own computer. NEVER use it on a server.

It makes a throw-away RSA key, serves the matching public key in the shape of a Cognito JWKS,
and signs access tokens with the same claims Cognito uses. The API verifies them with exactly
the same code as in production (CognitoVerifier), so everything except "who issued the key" is
real. The key lives only in memory: restart the dev server and old tokens stop working.
"""
import time

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

from .jwt_auth import CognitoVerifier, issuer_for

REGION, POOL_ID, CLIENT_ID = "dev-region-1", "dev-region-1_DEVPOOL", "dev-client"


class DevIssuer:
    def __init__(self):
        self.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        public = jwt.algorithms.RSAAlgorithm.to_jwk(self.key.public_key(), as_dict=True)
        self.jwk = {**public, "kid": "dev-key-1", "alg": "RS256", "use": "sig"}

    def fetch(self, url: str) -> dict:                      # stands in for the HTTPS download
        return {"keys": [self.jwk]}

    def verifier(self) -> CognitoVerifier:
        return CognitoVerifier(REGION, POOL_ID, CLIENT_ID, fetch=self.fetch)

    # [snip:mint]
    def mint(self, username: str, groups=(), minutes: int = 60) -> str:
        claims = {"sub": f"sub-{username}", "username": username, "token_use": "access",
                  "client_id": CLIENT_ID, "iss": issuer_for(REGION, POOL_ID),
                  "exp": int(time.time()) + minutes * 60, "iat": int(time.time())}
        if groups:
            claims["cognito:groups"] = list(groups)
        return jwt.encode(claims, self.key, algorithm="RS256", headers={"kid": self.jwk["kid"]})
    # [/snip]
