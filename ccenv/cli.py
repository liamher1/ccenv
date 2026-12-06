"""CLI entry point: parses subcommands and dispatches to ops functions."""
import argparse
import sys

from ccenv.ops import cmd_apply, cmd_init, cmd_status, cmd_switch


def main() -> None:
    """Parse argv and invoke the matching cmd_* function; exits 1 on expected errors."""
    parser = argparse.ArgumentParser(
        prog="ccenv",
        description="Manage ~/.claude/ configuration profiles",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="Set up ~/.ccenv/ and create an example profile")

    p_apply = sub.add_parser("apply", help="Apply a profile to ~/.claude/")
    p_apply.add_argument("profile", help="Profile name")

    p_switch = sub.add_parser("switch", help="Switch to a different profile")
    p_switch.add_argument("profile", help="Profile name")

    sub.add_parser("status", help="Show the active profile")

    args = parser.parse_args()

    try:
        if args.command == "init":
            cmd_init()
        elif args.command == "apply":
            cmd_apply(args.profile)
        elif args.command == "switch":
            cmd_switch(args.profile)
        elif args.command == "status":
            cmd_status()
    except (FileNotFoundError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
