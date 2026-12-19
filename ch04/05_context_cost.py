"""Why agent costs grow faster than the number of steps: history is resent every call."""
INSTRUCTIONS, TOOL_RESULT, MODEL_MESSAGE = 800, 600, 150
PRICE_IN, PRICE_OUT = 1.0, 5.0  # example dollars per million tokens, not real prices

# [snip:ctx]
history = INSTRUCTIONS
total_in = total_out = 0
print("step  input tokens sent  cumulative input")
for step in range(1, 11):
    total_in += history           # the whole history is read again on this call
    total_out += MODEL_MESSAGE
    print(f"{step:>4}  {history:>17,}  {total_in:>16,}")
    history += TOOL_RESULT + MODEL_MESSAGE
# [/snip]
cost = total_in / 1e6 * PRICE_IN + total_out / 1e6 * PRICE_OUT
print(f"\ninput {total_in:,} + output {total_out:,} tokens")
print(f"~ ${cost:.4f} at the illustrative prices")
print(f"a naive guess (10 x first call) would say {10 * INSTRUCTIONS:,} input tokens")
