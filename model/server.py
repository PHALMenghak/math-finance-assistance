import os
import time
import torch
from fastapi import FastAPI
from pydantic import BaseModel
from transformers import AutoTokenizer, AutoModelForCausalLM

# Keep CPU thread count optimal for Docker Desktop's Linux VM
torch.set_num_threads(int(os.getenv("TORCH_THREADS", "4")))

MODEL_ID = os.getenv("MODEL_ID", "Qwen/Qwen2.5-0.5B-Instruct")

# Must match the exact system prompt used during Colab fine-tuning
SYSTEM_PROMPT = (
    "You are a Step-by-Step Math & Financial Tutor. Always reply strictly using this exact format:\n"
    "Given:\n"
    "Formula:\n"
    "Step-by-Step Calculation:\n"
    "Final Answer:"
)

print(f"Loading model from: {MODEL_ID} ...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
model = AutoModelForCausalLM.from_pretrained(MODEL_ID, torch_dtype=torch.float32)
model.eval()
print("Model loaded and ready!")

app = FastAPI()


class GenerateRequest(BaseModel):
    prompt: str
    max_new_tokens: int = 200
    temperature: float = 0.1


@app.get("/health")
def health():
    return {"status": "ok", "model_id": MODEL_ID}


@app.post("/generate")
def generate(req: GenerateRequest):
    start = time.perf_counter()
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": req.prompt},
    ]
    text_input = tokenizer.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True
    )
    inputs = tokenizer(text_input, return_tensors="pt")

    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=req.max_new_tokens,
            do_sample=True,
            temperature=max(req.temperature, 0.1),
            pad_token_id=tokenizer.eos_token_id,
        )

    new_tokens = outputs[0][inputs["input_ids"].shape[1]:]
    reply = tokenizer.decode(new_tokens, skip_special_tokens=True).strip()
    latency_ms = round((time.perf_counter() - start) * 1000, 1)
    return {"text": reply, "latency_ms": latency_ms}