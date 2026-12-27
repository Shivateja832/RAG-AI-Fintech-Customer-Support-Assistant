from __future__ import annotations

import json

from app.evaluation import evaluate
from app.main import get_engine


if __name__ == "__main__":
    print(json.dumps(evaluate(get_engine()), indent=2))
