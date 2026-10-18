"""Converts toxicshield_model (PyTorch) into a small int8 ONNX model in toxicshield_onnx/.

Run: .venv\\Scripts\\python.exe tools\\export_onnx.py
"""
import shutil
from pathlib import Path

import onnx
import torch
from onnxruntime.quantization import QuantType, quantize_dynamic
from transformers import AutoModelForSequenceClassification, AutoTokenizer

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "toxicshield_model"
OUT = ROOT / "toxicshield_onnx"
FP32 = OUT / "model_fp32.onnx"
INT8 = OUT / "model_int8.onnx"


class LogitsOnly(torch.nn.Module):
    def __init__(self, model):
        super().__init__()
        self.model = model

    def forward(self, input_ids, attention_mask):
        return self.model(input_ids=input_ids, attention_mask=attention_mask).logits


def main():
    OUT.mkdir(exist_ok=True)
    tokenizer = AutoTokenizer.from_pretrained(SRC)
    model = AutoModelForSequenceClassification.from_pretrained(SRC).eval()
    sample = tokenizer(["hello world", "a second, longer example sentence"], padding=True, return_tensors="pt")

    batch, seq = torch.export.Dim("batch"), torch.export.Dim("sequence", max=512)
    torch.onnx.export(
        LogitsOnly(model).eval(),
        (sample["input_ids"], sample["attention_mask"]),
        str(FP32),
        input_names=["input_ids", "attention_mask"],
        output_names=["logits"],
        dynamic_shapes={"input_ids": {0: batch, 1: seq}, "attention_mask": {0: batch, 1: seq}},
        dynamo=True,
        external_data=False,
    )
    # The exporter's shape annotations confuse the quantizer's shape inference; drop them.
    graph_model = onnx.load(str(FP32))
    del graph_model.graph.value_info[:]
    onnx.save(graph_model, str(FP32))
    quantize_dynamic(str(FP32), str(INT8), weight_type=QuantType.QInt8)

    for name in ("tokenizer.json", "tokenizer_config.json", "config.json", "label_map.json"):
        shutil.copy(SRC / name, OUT / name)

    for f in (FP32, INT8):
        print(f"{f.name}: {f.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
