"""Why full fine-tuning needs a big machine and LoRA does not: memory arithmetic. Offline.

Rule of thumb for training with the Adam optimiser in mixed precision, per trained number:
2 bytes for the weight (bf16), 2 for its gradient, and 8 for Adam's two running averages (fp32),
so 12 bytes. A frozen number costs only its 2 bytes of weight. Activations (the working memory
of a forward pass) come on top and depend on batch size and length; they are left out here.
"""
GB = 1e9
BYTES_TRAINED, BYTES_FROZEN = 12, 2


# [snip:memory]
def training_memory_gb(total_params: float, trained_params: float) -> float:
    frozen = total_params - trained_params
    return (trained_params * BYTES_TRAINED + frozen * BYTES_FROZEN) / GB
# [/snip]


for name, total in [("1B model", 1e9), ("8B model", 8e9), ("70B model", 70e9)]:
    full = training_memory_gb(total, total)
    lora = training_memory_gb(total, total * 0.0078)       # rank 16 on attention: 0.78% (see 01)
    print(f"{name:<10} full fine-tuning {full:>7.0f} GB   LoRA rank 16 {lora:>6.0f} GB")
print("\nA single data-centre GPU has tens of GB of memory (check the instance you choose).")
print("Full fine-tuning of the 8B model must be spread over several GPUs; LoRA nearly fits one.")
