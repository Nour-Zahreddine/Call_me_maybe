from pydantic import BaseModel, ConfigDict
from llm_sdk import Small_LLM_Model
from src.checker import check_function_call
import numpy as np

MAX_TOKENS = 256


class LLMModel(BaseModel):
    model: Small_LLM_Model
    function_def: list[dict]
    model_config = ConfigDict(arbitrary_types_allowed=True)

    def check_candidate(self, text: str, candidate_id: int) -> str:
        candidate_text = text + self.model.decode([candidate_id])
        return check_function_call(candidate_text, self.function_def)

    def next_token(self, logits: list[float], k: int = 128) -> np.ndarray:
        logits = np.asarray(logits).reshape(-1)
        k = min(k, len(logits))
        candidates = np.argpartition(logits, -k)[-k:]
        return candidates[np.argsort(logits[candidates])[::-1]]

    def generate(self, prompt: str) -> str | None:
        eos_token_id = self.model._tokenizer.eos_token_id
        sequence = self.model.encode(prompt)[0].tolist()
        generated: list[int] = []
        text = ""

        for _ in range(MAX_TOKENS):
            logits = self.model.get_logits_from_input_ids(sequence)
            candidates = self.next_token(logits, 128)
            chosen = None
            chosen_status = "invalid"

            for candidate in candidates:
                candidate = int(candidate)
                if candidate == eos_token_id:
                    continue
                status = self.check_candidate(text, candidate)
                if status != "invalid":
                    chosen = candidate
                    chosen_status = status
                    break
            if chosen is None:
                return None
            generated.append(chosen)
            sequence.append(chosen)
            text += self.model.decode([chosen])
            if chosen_status == "complete":
                return text
        return None
