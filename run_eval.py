"""Held-out evaluation: seeds 1-5 x noise 0.3/0.5/0.7 (threshold tuned earlier on seeds 101-102 only)."""
import json, sys
from lifeline import evaluate, belief

TH = (0.4, 0.6, belief.DEFAULT_THRESHOLD, 1.0, 1.2)


def main():
    res = evaluate.run_many([1, 2, 3, 4, 5], [0.3, 0.5, 0.7], thresholds=TH, workers=4)
    json.dump(res, open("results/eval.json", "w"), indent=1)
    print("saved", len(res), "runs")


if __name__ == "__main__":
    main()
