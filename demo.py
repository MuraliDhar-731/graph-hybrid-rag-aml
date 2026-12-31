"""Zero-dependency CLI."""
import argparse
import json
from engine import InvestigationEngine


def main():
    parser = argparse.ArgumentParser(description="Investigate synthetic graph evidence")
    parser.add_argument("--entity", default="A001")
    parser.add_argument("--query", default="What evidence requires analyst review?")
    parser.add_argument("--hops", default=4, type=int, choices=range(1, 5))
    args = parser.parse_args()
    try:
        result = InvestigationEngine().investigate(args.entity, args.query, args.hops)
    except KeyError:
        parser.error("Unknown synthetic entity")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
