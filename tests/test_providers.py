"""Offline tests for provider specs and routing by data sensitivity."""
import pytest

from aie.providers import DEFAULT_POLICY, Route, RoutingPolicy, parse_spec


def test_only_the_first_colon_splits_provider_from_name():
    s = parse_spec("ollama:gpt-oss:20b")
    assert (s.provider, s.name) == ("ollama", "gpt-oss:20b")
    assert parse_spec("Bedrock:fast").provider == "bedrock"


@pytest.mark.parametrize("bad", ["fast", ":fast", "bedrock:", ""])
def test_bad_specs_are_refused(bad):
    with pytest.raises(ValueError):
        parse_spec(bad)


def test_default_policy_keeps_confidential_data_local():
    assert DEFAULT_POLICY.pick("confidential").spec.startswith("ollama:")
    assert DEFAULT_POLICY.pick("public").spec == "bedrock:smart"


def test_unknown_level_is_an_error_not_a_default():
    with pytest.raises(ValueError):
        DEFAULT_POLICY.pick("secret")


def test_tool_need_skips_routes_without_tools_and_can_fail_closed():
    policy = RoutingPolicy({"internal": [Route("a:x", "no tools"), Route("b:y", "tools")]})
    assert policy.pick("internal", needs_tools=True, tool_capable={"b:y"}).spec == "b:y"
    with pytest.raises(LookupError):
        policy.pick("internal", needs_tools=True, tool_capable=set())
