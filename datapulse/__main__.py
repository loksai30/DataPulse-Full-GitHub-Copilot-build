import argparse

from datapulse.core.security import generate_encryption_key

parser = argparse.ArgumentParser(description="DataPulse utilities")
parser.add_argument("command", choices=["generate-key"])
args = parser.parse_args()
if args.command == "generate-key":
    print(generate_encryption_key())
