"""Choose a chat model from a short string, and route by how sensitive the data is."""
from dataclasses import dataclass

from . import config


@dataclass(frozen=True)
class ModelSpec:
    provider: str  # 'bedrock', 'ollama', 'openai', ...
    name: str      # a tier ('fast'), or a model tag. The name may itself contain ':'


# [snip:parse]
def parse_spec(spec: str) -> ModelSpec:
    """'bedrock:fast' or 'ollama:gpt-oss:20b'. Only the FIRST colon separates the provider."""
    provider, sep, name = spec.partition(":")
    if not sep or not provider or not name:
        raise ValueError(f"'{spec}' is not 'provider:name' (for example 'bedrock:fast').")
    return ModelSpec(provider.strip().lower(), name.strip())
# [/snip]


def build_model(spec: str, **kwargs):
    """Return a LangChain chat model. Imports are lazy, so unused providers need no package."""
    s = parse_spec(spec)
    if s.provider == "bedrock":
        from .models import chat

        if s.name in ("fast", "smart"):
            return chat(s.name, **kwargs)
        from langchain_aws import ChatBedrockConverse

        return ChatBedrockConverse(model=s.name, region_name=config.AWS_REGION, **kwargs)
    if s.provider == "ollama":
        from langchain_ollama import ChatOllama

        return ChatOllama(model=s.name, **kwargs)
    from langchain.chat_models import init_chat_model

    return init_chat_model(s.name, model_provider=s.provider, **kwargs)


# --- routing by data sensitivity -------------------------------------------------------

LEVELS = ("public", "internal", "confidential")


@dataclass(frozen=True)
class Route:
    spec: str
    why: str


# [snip:policy]
@dataclass
class RoutingPolicy:
    """Which model may see which class of data. The rules are plain data a reviewer can read."""

    rules: dict  # level -> list of Route, best first

    def pick(self, level: str, *, needs_tools: bool = False, tool_capable=()) -> Route:
        if level not in LEVELS:
            raise ValueError(f"Unknown data level '{level}'. Use one of {LEVELS}.")
        for route in self.rules.get(level, []):
            if needs_tools and route.spec not in tool_capable:
                continue
            return route
        raise LookupError(f"No allowed model for '{level}' data"
                          + (" that supports tools." if needs_tools else "."))
# [/snip]


DEFAULT_POLICY = RoutingPolicy(
    {
        "public": [Route("bedrock:smart", "strongest model; nothing sensitive in the prompt")],
        "internal": [Route("bedrock:fast", "stays in your AWS account and region")],
        "confidential": [Route("ollama:gpt-oss:20b", "never leaves this machine")],
    }
)
