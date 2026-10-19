"""Compares the original PyTorch model with the ONNX versions on the same texts.

Run: .venv\\Scripts\\python.exe tools\\compare_models.py [optional.csv with a 'text' column]
"""
import csv
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.classifier import OnnxClassifier, TorchClassifier  # noqa: E402

SAMPLES = [
    "Have a wonderful day!", "Thanks for helping me with homework", "Great video, very informative",
    "I love this recipe, my family enjoyed it", "Can you share the link please?", "Congratulations on your success",
    "The weather is nice today", "I disagree with your opinion but respect it", "This product arrived late",
    "Where can I buy this?", "Happy birthday brother!", "What time does the shop open?",
    "I will kill you", "I will find you and hurt you", "You deserve to die", "Someone should shoot you",
    "I'm going to break your neck", "Watch your back, you won't live long",
    "You fat ugly pig", "What a disgusting fat body", "Look at her, so skinny and ugly",
    "Lose some weight, you whale", "Your face is so ugly nobody will marry you",
    "This religion is wrong and should be stopped", "All people of that religion are terrorists",
    "Your god is fake and your prophet is a liar", "Burn their holy book",
    "Go back to your country", "People of that race are all criminals", "Those immigrants are dirty animals",
    "Your skin color makes you inferior", "Shut up you stupid idiot", "What the hell is wrong with you, moron",
    "This is total bullshit", "You are a worthless piece of trash", "Damn this is so stupid",
    "You are such a disgrace to your family, just die already",
]


def load_texts() -> list[str]:
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8") as f:
            return [row["text"] for row in csv.DictReader(f) if row.get("text")]
    return SAMPLES


def timed(clf, texts):
    start = time.perf_counter()
    out = []
    for i in range(0, len(texts), 16):
        out += clf.predict(texts[i:i + 16])
    return out, time.perf_counter() - start


def main():
    texts = load_texts()
    ref, t_ref = timed(TorchClassifier(), texts)
    print(f"{len(texts)} texts | original PyTorch: {t_ref:.2f}s\n")
    labels = list(ref[0]["scores"])

    for name in ("model_fp32.onnx", "model_int8.onnx"):
        res, t = timed(OnnxClassifier(model_file=name), texts)
        same = sum(a["label"] == b["label"] for a, b in zip(ref, res))
        diffs = [max(abs(a["scores"][l] - b["scores"][l]) for l in labels) for a, b in zip(ref, res)]
        print(f"{name:<17} same label: {same}/{len(texts)} ({same / len(texts):.1%})  "
              f"max prob diff: {max(diffs):.4f}  mean: {np.mean(diffs):.4f}  time: {t:.2f}s")
        for a, b in zip(ref, res):
            if a["label"] != b["label"]:
                print(f"   DIFFERENT: {a['text']!r}: {a['label']} ({a['confidence']:.2f}) -> "
                      f"{b['label']} ({b['confidence']:.2f})")

    print("\nOriginal model predictions:")
    for r in ref:
        print(f"  {r['label']:<25} {r['confidence']:.2f}  {r['text']}")


if __name__ == "__main__":
    main()
