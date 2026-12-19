"""Start a serverless LoRA fine-tuning job on SageMaker AI with the files built in step 2.

Follows the SFTTrainer example of the SageMaker AI developer guide ("Supervised fine-tuning").
    uv run python ch40/03_launch_sft.py s3://YOUR-BUCKET/sft/train.jsonl
Needs: `pip install sagemaker` (version 3), a Region where serverless customization is offered,
and a SageMaker execution role. YOU run this; it bills for the training you start.
Hyperparameter values are the guide's example values, a starting point and not a tuned choice.
"""
import sys

from sagemaker.train import SFTTrainer

train_data = sys.argv[1]
# [snip:trainer]
trainer = SFTTrainer(
    model_id="meta-textgeneration-llama-3-1-8b-instruct",     # the guide's example model id
    train_data=train_data,
    hyperparameters={
        "max_epochs": 3,
        "learning_rate": 5e-5,
        "global_batch_size": 32,
        "lora_rank": 16,
    },
)
# [/snip]
trainer.train()
print("training submitted; follow it in SageMaker Studio (Models, then your customization job)")
