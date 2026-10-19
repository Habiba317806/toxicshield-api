"""Loads the trained ToxicShield model and runs predictions.

Two backends with the same predict() output:
- "onnx":  small int8 model in toxicshield_onnx/ (no PyTorch needed, ~70 MB) - used for deployment
- "torch": original model in toxicshield_model/ (needs torch + transformers)
load_classifier() picks ONNX when its model file exists, unless MODEL_BACKEND=torch.
"""
import json
import os
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent  # project folder (models live there)
MODEL_DIR = ROOT / "toxicshield_model"
ONNX_DIR = ROOT / "toxicshield_onnx"
ONNX_FILE = os.getenv("ONNX_FILE", "model_int8.onnx")
NON_TOXIC_LABEL = "Non-Toxic"
MAX_LENGTH = 512
CHUNK_SIZE = int(os.getenv("PREDICT_CHUNK_SIZE", "2"))


def _softmax(logits: np.ndarray) -> np.ndarray:
    e = np.exp(logits - logits.max(axis=-1, keepdims=True))
    return e / e.sum(axis=-1, keepdims=True)


def _format(texts, probs, id2label) -> list[dict]:
    results = []
    for text, row in zip(texts, probs):
        idx = int(row.argmax())
        label = id2label[idx]
        results.append(
            {
                "text": text,
                "label": label,
                "is_toxic": label != NON_TOXIC_LABEL,
                "confidence": round(float(row[idx]), 4),
                "scores": {id2label[i]: round(float(p), 4) for i, p in enumerate(row)},
            }
        )
    return results


class OnnxClassifier:
    def __init__(self, model_dir: Path = ONNX_DIR, model_file: str = ONNX_FILE):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self.device = "cpu (onnx)"
        self.tokenizer = Tokenizer.from_file(str(model_dir / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=MAX_LENGTH)
        self.tokenizer.enable_padding(pad_id=0, pad_token="[PAD]")
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = int(os.getenv("ORT_THREADS", "0"))  # 0 = auto
        # Free memory after each run instead of keeping a growing pool (matters on 512 MB hosts)
        opts.enable_cpu_mem_arena = False
        opts.enable_mem_pattern = False
        self.session = ort.InferenceSession(
            str(model_dir / model_file), opts, providers=["CPUExecutionProvider"]
        )
        config = json.loads((model_dir / "config.json").read_text(encoding="utf-8"))
        self.id2label = {int(k): v for k, v in config["id2label"].items()}

    def predict(self, texts: list[str]) -> list[dict]:
        # Small chunks keep peak memory low (attention memory grows with batch x length^2)
        logits = np.concatenate([self._logits(texts[i:i + CHUNK_SIZE]) for i in range(0, len(texts), CHUNK_SIZE)])
        return _format(texts, _softmax(logits), self.id2label)

    def _logits(self, texts: list[str]) -> np.ndarray:
        encodings = self.tokenizer.encode_batch(texts)
        feeds = {
            "input_ids": np.array([e.ids for e in encodings], dtype=np.int64),
            "attention_mask": np.array([e.attention_mask for e in encodings], dtype=np.int64),
        }
        return self.session.run(["logits"], feeds)[0]


class TorchClassifier:
    def __init__(self, model_dir: Path = MODEL_DIR):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        self._torch = torch
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.tokenizer = AutoTokenizer.from_pretrained(model_dir)
        self.model = AutoModelForSequenceClassification.from_pretrained(model_dir)
        self.model.to(self.device).eval()
        self.id2label = {int(k): v for k, v in self.model.config.id2label.items()}

    def predict(self, texts: list[str]) -> list[dict]:
        torch = self._torch
        inputs = self.tokenizer(
            texts, padding=True, truncation=True, max_length=MAX_LENGTH, return_tensors="pt"
        ).to(self.device)
        with torch.inference_mode():
            logits = self.model(**inputs).logits.cpu().numpy()
        return _format(texts, _softmax(logits), self.id2label)


def load_classifier():
    backend = os.getenv("MODEL_BACKEND", "").lower()
    if backend == "torch" or (backend != "onnx" and not (ONNX_DIR / ONNX_FILE).exists()):
        return TorchClassifier()
    return OnnxClassifier()


# Backwards-compatible name
ToxicShieldClassifier = load_classifier


if __name__ == "__main__":
    import sys

    clf = load_classifier()
    print(f"backend: {type(clf).__name__}")
    samples = sys.argv[1:] or ["Have a wonderful day!", "I will kill you"]
    for r in clf.predict(samples):
        print(f"{r['label']:<26} {r['confidence']:.2%}  toxic={r['is_toxic']}  | {r['text']}")
