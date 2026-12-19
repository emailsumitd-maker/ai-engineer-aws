import asyncio
import base64
import json
import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from aie.agentcore_app import build_agentcore_app
from aie.api_prod import build_prod_app
from aie.jwt_auth import AuthError, CognitoVerifier, issuer_for
from aie.runs import OfflineRunner
from aie.sse import parse_sse

from asgi_client import call, run

REGION, POOL, CLIENT = "eu-north-1", "eu-north-1_TEST", "client123"
ISS = issuer_for(REGION, POOL)


def make_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def jwk_of(key, kid):
    data = jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key(), as_dict=True)
    return {**data, "kid": kid, "alg": "RS256", "use": "sig"}


KEY, OTHER = make_key(), make_key()


class Jwks:
    """A fake of the Cognito JWKS endpoint that counts how often it is called."""
    def __init__(self, *keys):
        self.keys, self.calls = list(keys), 0

    def __call__(self, url):
        assert url == f"{ISS}/.well-known/jwks.json"
        self.calls += 1
        return {"keys": self.keys}


def token(key=KEY, kid="k1", **over):
    claims = {"sub": "u-1", "iss": ISS, "token_use": "access", "client_id": CLIENT,
              "exp": int(time.time()) + 600, "username": "dana", **over}
    claims = {k: v for k, v in claims.items() if v is not None}
    return jwt.encode(claims, key, algorithm="RS256", headers={"kid": kid})


@pytest.fixture
def jwks():
    return Jwks(jwk_of(KEY, "k1"))


@pytest.fixture
def verifier(jwks):
    return CognitoVerifier(REGION, POOL, CLIENT, fetch=jwks)


# ---------- token checks ----------------------------------------------------------------
def test_a_good_token_gives_claims(verifier):
    assert verifier.verify(token())["sub"] == "u-1"


@pytest.mark.parametrize("bad, why", [
    (lambda: token(exp=int(time.time()) - 3600), "expired"),
    (lambda: token(iss="https://cognito-idp.eu-north-1.amazonaws.com/other"), "InvalidIssuer"),
    (lambda: token(token_use="id"), "not an access token"),
    (lambda: token(client_id="someone-else"), "another app client"),
    (lambda: token(key=OTHER), "InvalidSignature"),
    (lambda: token(kid="nope"), "unknown signing key"),
    (lambda: token(sub=None), "MissingRequiredClaim"),
    (lambda: "not.a.jwt", "not a JWT"),
])
def test_bad_tokens_are_refused(verifier, bad, why):
    with pytest.raises(AuthError) as err:
        verifier.verify(bad())
    assert why.lower() in str(err.value).lower()


def test_algorithm_confusion_and_none_are_refused(verifier):
    pem_as_secret = jwk_of(KEY, "k1")["n"]
    forged = jwt.encode({"sub": "x", "iss": ISS}, pem_as_secret, algorithm="HS256",
                        headers={"kid": "k1"})
    with pytest.raises(AuthError, match="not allowed"):
        verifier.verify(forged)
    def b64(obj):
        return base64.urlsafe_b64encode(json.dumps(obj).encode()).rstrip(b"=")

    header, body = b64({"alg": "none", "kid": "k1"}), b64({"sub": "x", "iss": ISS})
    with pytest.raises(AuthError, match="not allowed"):
        verifier.verify(f"{header.decode()}.{body.decode()}.")


def test_keys_are_cached_and_refreshed_only_when_needed():
    clock = [1000.0]
    jwks = Jwks(jwk_of(KEY, "k1"))
    v = CognitoVerifier(REGION, POOL, CLIENT, fetch=jwks)
    v.keys.now = lambda: clock[0]
    v.verify(token())
    v.verify(token())
    assert jwks.calls == 1                                  # cached
    jwks.keys.append(jwk_of(OTHER, "k2"))                   # Cognito rotated: a new key appears
    for _ in range(5):                                      # junk tokens with an unknown kid
        with pytest.raises(AuthError):
            v.verify(token(key=OTHER, kid="k9"))
    assert jwks.calls == 1                                  # rate limited: no refetch yet
    clock[0] += 31
    assert v.verify(token(key=OTHER, kid="k2"))["sub"] == "u-1"
    assert jwks.calls == 2


# ---------- the API ---------------------------------------------------------------------
@pytest.fixture
def app(tmp_path, verifier):
    return build_prod_app(OfflineRunner(tmp_path / "t.jsonl"), verifier,
                          ["http://localhost:8501"], max_active_per_user=2)


def auth(**over):
    return {"Authorization": f"Bearer {token(**over)}"}


def post(app, path, body, headers):
    return run(call(app, "POST", path, body, headers))


def get(app, path, headers):
    return run(call(app, "GET", path, b"", headers))


def test_no_token_or_a_bad_token_is_401_and_health_is_open(app):
    assert get(app, "/health", {})[0] == 200
    status, hdrs, _ = post(app, "/runs", {"cve_id": "CVE-2099-0001"}, {})
    assert status == 401 and hdrs["www-authenticate"] == "Bearer"
    assert post(app, "/runs", {"cve_id": "CVE-2099-0001"}, auth(client_id="x"))[0] == 401
    # the internal secret of the inner app is not a way in either
    guess = {"Authorization": "Bearer abc"}
    assert post(app, "/runs", {"cve_id": "CVE-2099-0001"}, guess)[0] == 401


def test_a_signed_in_user_can_start_and_stream_a_run(app):
    status, _, body = post(app, "/runs", {"cve_id": "CVE-2099-0001"}, auth())
    assert status == 201
    run_id = json.loads(body)["run_id"]
    status, hdrs, payload = get(app, f"/runs/{run_id}/events", auth())
    assert status == 200 and hdrs["content-type"].startswith("text/event-stream")
    assert [e["event"] for e in parse_sse(payload.decode())][-2:] == ["interrupt", "done"]


def test_runs_are_private_to_their_owner(app):
    run_id = json.loads(post(app, "/runs", {"cve_id": "CVE-2099-0001"}, auth())[2])["run_id"]
    other = auth(sub="u-2", username="eve")
    assert get(app, f"/runs/{run_id}", other)[0] == 404
    assert get(app, f"/runs/{run_id}/events", other)[0] == 404
    assert get(app, f"/runs/{run_id}", auth())[0] == 200


def test_only_approvers_may_approve_and_their_name_comes_from_the_token(app):
    run_id = json.loads(post(app, "/runs", {"cve_id": "CVE-2099-0001"}, auth())[2])["run_id"]
    # the owner is not an approver
    assert post(app, f"/runs/{run_id}/approve", {"approved": True}, auth())[0] == 403
    boss = auth(**{"cognito:groups": ["approvers"]})
    status, _, _ = post(app, f"/runs/{run_id}/approve", {"approved": True, "by": "someone-else"},
                        boss)
    assert status == 202
    events = get(app, f"/runs/{run_id}/events", auth())[2].decode()
    assert "dana" in events and "someone-else" not in events


def test_an_approver_who_is_not_the_owner_still_cannot_touch_the_run(app):
    run_id = json.loads(post(app, "/runs", {"cve_id": "CVE-2099-0001"}, auth())[2])["run_id"]
    boss2 = auth(sub="u-9", username="rita", **{"cognito:groups": ["approvers"]})
    assert post(app, f"/runs/{run_id}/approve", {"approved": True}, boss2)[0] == 404


def test_active_runs_per_user_are_capped(app):
    ids = [post(app, "/runs", {"cve_id": "CVE-2099-0001"}, auth())[0] for _ in range(3)]
    assert ids == [201, 201, 400]                           # urgent runs wait for approval
    assert post(app, "/runs", {"cve_id": "CVE-2099-0001"}, auth(sub="u-2"))[0] == 201


# ---------- AgentCore contract ----------------------------------------------------------
def test_agentcore_ping_and_streamed_invocation(tmp_path):
    app = build_agentcore_app(OfflineRunner(tmp_path / "t.jsonl"))
    status, hdrs, body = run(call(app, "GET", "/ping"))
    assert status == 200 and json.loads(body) == {"status": "Healthy"}
    status, hdrs, body = run(call(app, "POST", "/invocations", {"cve_id": "CVE-2099-0001"}))
    assert status == 200 and hdrs["content-type"].startswith("text/event-stream")
    lines = [json.loads(x[6:]) for x in body.decode().split("\n\n") if x.startswith("data: ")]
    assert [e["event"] for e in lines][-2:] == ["interrupt", "done"]
    run_id = lines[0]["run_id"]
    status, _, body = run(call(app, "POST", "/invocations", {"run_id": run_id, "approved": True}))
    resumed = [json.loads(x[6:])["event"] for x in body.decode().split("\n\n") if x]
    assert resumed[-2:] == ["result", "done"] and "interrupt" not in resumed


def test_agentcore_rejects_bad_input(tmp_path):
    app = build_agentcore_app(OfflineRunner(tmp_path / "t.jsonl"))
    assert run(call(app, "POST", "/invocations", b"nope"))[0] == 400
    assert run(call(app, "POST", "/invocations", {"cve_id": "bad"}))[0] == 400
    unknown = {"run_id": "run-9999", "approved": True}
    assert run(call(app, "POST", "/invocations", unknown))[0] == 404


# ---------- keepalive -------------------------------------------------------------------
def test_quiet_streams_get_keepalive_comments_and_quick_ones_do_not():
    from aie.api_prod import SseKeepalive

    async def slow_stream(scope, receive, send):
        await send({"type": "http.response.start", "status": 200,
                    "headers": [(b"content-type", b"text/event-stream")]})
        await send({"type": "http.response.body", "body": b"id: 1\nevent: a\ndata: {}\n\n",
                    "more_body": True})
        await asyncio.sleep(0.12)                         # a slow model step
        await send({"type": "http.response.body", "body": b"id: 2\nevent: b\ndata: {}\n\n",
                    "more_body": False})

    async def quick_json(scope, receive, send):
        await send({"type": "http.response.start", "status": 200,
                    "headers": [(b"content-type", b"application/json")]})
        await asyncio.sleep(0.12)
        await send({"type": "http.response.body", "body": b"{}"})

    status, _, body = run(call(SseKeepalive(slow_stream, every=0.03), "GET", "/x"))
    text = body.decode()
    assert text.count(": keepalive") >= 2
    assert [e["id"] for e in parse_sse(text)] == [1, 2]    # comments are ignored by the parser
    assert text.endswith("data: {}\n\n")
    assert b"keepalive" not in run(call(SseKeepalive(quick_json, every=0.03), "GET", "/x"))[2]
