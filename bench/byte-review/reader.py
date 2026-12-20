"""Generate a local, self-scoring pilot for byte-program review."""
import argparse
import json
from pathlib import Path

import review


def task(source, question, expected, evaluator, check):
    doc = review.document([source.encode()], evaluator)
    program = doc["programs"][0]
    table = list(map(int, program["nodes"][-1]["values"]))
    if check(table) != expected:
        raise ValueError(f"task answer disagrees with table for {source}")
    return dict(source=source, question=question, answer=expected, page=review.render(doc, "html"))


def generate(evaluator):
    # Pairs have the same operation shape and different parameters.
    cases = [
        task(":=x<48?x+7:x<91?x-11:x", "What output does byte 68 produce?", 57,
             evaluator, lambda t: t[68]),
        task(":=x<39?x+8:x<85?x-14:x", "What output does byte 73 produce?", 59,
             evaluator, lambda t: t[73]),
        task("u64=x>5?x*2:x", "What is the sum for input bytes 4, 5, 6, 8?", 37,
             evaluator, lambda t: sum(t[i] for i in [4, 5, 6, 8])),
        task("u64=x>6?x*2:x", "What is the sum for input bytes 3, 6, 7, 9?", 41,
             evaluator, lambda t: sum(t[i] for i in [3, 6, 7, 9])),
        task(":=x-12<17?1:0", "How many of the 256 input bytes produce 1?", 17,
             evaluator, lambda t: t.count(1)),
        task(":=x-19<13?1:0", "How many of the 256 input bytes produce 1?", 13,
             evaluator, lambda t: t.count(1)),
    ]
    data = json.dumps(cases, separators=(",", ":")).replace("<", "\\u003c")
    return (review.HERE / "reader.html.in").read_text().replace("@CASES@", data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evaluator", type=Path, required=True)
    print(generate(parser.parse_args().evaluator.resolve()))
