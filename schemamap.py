import sys
import argparse
from ui.app import App


def main() -> None:
    parser = argparse.ArgumentParser(description="SchemaMap - Database Schema Manager")
    parser.add_argument("--workspace", "-w", help="Path to workspace directory (overrides config)")
    args = parser.parse_args()

    app = App(workspace_override=args.workspace)
    app.run()


if __name__ == "__main__":
    main()
