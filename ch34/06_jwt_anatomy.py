"""Take a token apart by hand, then tamper with it. Runs offline, no AWS."""
import base64
import json

from aie.devauth import DevIssuer
from aie.jwt_auth import AuthError

issuer = DevIssuer()
verifier = issuer.verifier()
token = issuer.mint("dana", groups=["analysts"])


# [snip:parts]
def unpack(part: str) -> dict:
    """A JWT part is base64url JSON. Anyone can read it: it is signed, not secret."""
    return json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))


header, payload, signature = token.split(".")
print("header   ", unpack(header))
print("payload  ", {k: v for k, v in unpack(payload).items()
                  if k in ("username", "token_use", "client_id", "cognito:groups")})
print("signature", len(base64.urlsafe_b64decode(signature + "==")), "bytes (RSA-2048)")
# [/snip]

# [snip:tamper]
claims = unpack(payload)
claims["cognito:groups"] = ["analysts", "approvers"]            # promote ourselves
forged = base64.urlsafe_b64encode(json.dumps(claims).encode()).rstrip(b"=").decode()
tampered = ".".join([header, forged, signature])                # old signature, new payload
for label, candidate in [("original", token), ("tampered", tampered)]:
    try:
        verifier.verify(candidate)
        print(f"{label:<9} accepted")
    except AuthError as exc:
        print(f"{label:<9} refused: {exc}")
# [/snip]
