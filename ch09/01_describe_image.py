"""Ask a vision-capable model about an image or a PDF. Needs Bedrock and a file you choose.

Usage: uv run python ch09/01_describe_image.py PATH "your question"
"""
import sys
from pathlib import Path

from aie import llm, multimodal as mm
from aie.guard import BUDGET

path = Path(sys.argv[1])
question = sys.argv[2] if len(sys.argv) > 2 else "Describe what this shows, in three sentences."
suffix = path.suffix.lower()
block = mm.image_block(path) if suffix in mm.IMAGE_FORMATS else mm.document_block(path)

reply = llm.converse([mm.user_message(question, block)], tier="smart", max_tokens=500,
                     label="multimodal")
print(llm.text_of(reply))
print(BUDGET.summary())
