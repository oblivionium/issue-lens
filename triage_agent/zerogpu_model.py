"""Qwen inference function for a Hugging Face ZeroGPU Gradio Space.

Import this module only when MODEL_PROVIDER=zerogpu. ZeroGPU's docs recommend
loading the model at module scope and wrapping only the GPU call in @spaces.GPU.
"""

import spaces
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from triage_agent.settings import get_settings


_model_id = get_settings().model_id
_tokenizer = AutoTokenizer.from_pretrained(_model_id)
_model = AutoModelForCausalLM.from_pretrained(_model_id, torch_dtype="auto").to("cuda")
_model.eval()


@spaces.GPU(duration=45)
def generate_json(system_prompt: str, user_json: str) -> str:
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_json},
    ]
    input_ids = _tokenizer.apply_chat_template(
        messages,
        tokenize=True,
        add_generation_prompt=True,
        return_tensors="pt",
    ).to(_model.device)
    with torch.inference_mode():
        output = _model.generate(
            input_ids,
            max_new_tokens=1100,
            do_sample=False,
            pad_token_id=_tokenizer.eos_token_id,
        )
    generated = output[0, input_ids.shape[-1] :]
    return _tokenizer.decode(generated, skip_special_tokens=True)
