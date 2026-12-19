"""One place that builds chat models. Model IDs come from .env, never from code."""
from langchain_aws import ChatBedrockConverse

from . import config
from .lc_budget import BudgetCallback


def chat(tier: str = "fast", *, temperature: float = 0.0, max_tokens: int = 1000, **kwargs):
    """A Bedrock chat model for `tier` ('fast' or 'smart') with the budget guard attached.

    The AWS profile and region come from AWS_PROFILE / AWS_DEFAULT_REGION, which
    aie.config sets from your .env file.
    """
    return ChatBedrockConverse(
        model=config.model_id(tier),
        region_name=config.AWS_REGION,
        temperature=temperature,
        max_tokens=max_tokens,
        callbacks=[BudgetCallback()],
        **kwargs,
    )
