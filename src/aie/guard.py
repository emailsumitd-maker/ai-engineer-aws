"""A seatbelt for labs: stop before a loop or a typo costs real money."""
from dataclasses import dataclass, field

from . import config


class BudgetExceeded(RuntimeError):
    pass


@dataclass
class CallBudget:
    max_calls: int = config.MAX_MODEL_CALLS
    max_tokens: int = config.MAX_TOTAL_TOKENS
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    log: list = field(default_factory=list)

    # [snip:budget]
    def before_call(self) -> None:
        if self.calls >= self.max_calls:
            raise BudgetExceeded(
                f"Call limit reached ({self.max_calls}). Raise MAX_MODEL_CALLS in .env."
            )
        if self.input_tokens + self.output_tokens >= self.max_tokens:
            raise BudgetExceeded(
                f"Token limit reached ({self.max_tokens}). Raise MAX_TOTAL_TOKENS in .env."
            )

    def after_call(self, input_tokens: int, output_tokens: int, label: str = "") -> None:
        self.calls += 1
        self.input_tokens += input_tokens
        self.output_tokens += output_tokens
        self.log.append((label, input_tokens, output_tokens))
    # [/snip]

    def estimated_cost(self):
        if config.PRICE_IN_PER_1K is None or config.PRICE_OUT_PER_1K is None:
            return None
        return (self.input_tokens / 1000 * config.PRICE_IN_PER_1K
                + self.output_tokens / 1000 * config.PRICE_OUT_PER_1K)

    def summary(self) -> str:
        text = (f"{self.calls} calls, {self.input_tokens} input + "
                f"{self.output_tokens} output tokens")
        cost = self.estimated_cost()
        if cost is None:
            return text + " (set PRICE_* in .env for a cost estimate)"
        return text + f", about ${cost:.4f}"


BUDGET = CallBudget()
