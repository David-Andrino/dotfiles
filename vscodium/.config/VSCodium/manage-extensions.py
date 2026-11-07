#!/usr/bin/env python3

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote, unquote


EDITORS = {
    "vscode": {
        "binary": "code",
        "config": Path.home() / ".config/Code",
    },
    "vscode-insiders": {
        "binary": "code-insiders",
        "config": Path.home() / ".config/Code - Insiders",
    },
    "vscodium": {
        "binary": "codium",
        "config": Path.home() / ".config/VSCodium",
    },
    "vscodium-insiders": {
        "binary": "codium-insiders",
        "config": Path.home() / ".config/VSCodium - Insiders",
    },
}

DEFAULT_EXTENSIONS_DIR = (
    Path.home()
    / "dotfiles/vscodium/.config/VSCodium/extensions"
)


def get_editor(editor_name):
    editor = EDITORS[editor_name]
    binary = shutil.which(editor["binary"])

    if binary is None:
        raise RuntimeError(
            "Cannot find executable '{}'. Is it installed?"
            .format(editor["binary"])
        )

    return binary, editor["config"]


def get_profiles(config_dir):
    """
    Read native profile names from User/globalStorage/storage.json.

    The Default profile always exists. Named profiles are obtained
    from the userDataProfiles metadata.
    """
    storage_file = (
        config_dir / "User/globalStorage/storage.json"
    )

    if not storage_file.is_file():
        raise RuntimeError(
            "Cannot find profile metadata: {}".format(storage_file)
        )

    try:
        with storage_file.open("r", encoding="utf-8") as f:
            storage = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(
            "Cannot read {}: {}".format(storage_file, exc)
        )

    profiles = {"Default"}

    entries = storage.get("userDataProfiles", [])

    if isinstance(entries, list):
        for entry in entries:
            if isinstance(entry, dict):
                name = entry.get("name")
                if isinstance(name, str) and name.strip():
                    profiles.add(name)

    elif isinstance(entries, dict):
        for entry in entries.values():
            if isinstance(entry, dict):
                name = entry.get("name")
                if isinstance(name, str) and name.strip():
                    profiles.add(name)

    return sorted(profiles, key=str.casefold)


def run_command(command, check=True):
    return subprocess.run(
        command,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=check,
    )


def list_profiles(args):
    binary, config_dir = get_editor(args.editor)
    profiles = get_profiles(config_dir)

    print("Profiles in {}:".format(args.editor))
    for profile in profiles:
        print("  - {}".format(profile))


def extension_file(profile, extensions_dir):
    filename = quote(profile, safe="") + ".txt"
    return extensions_dir / filename


def export_profiles(args):
    binary, config_dir = get_editor(args.editor)
    profiles = get_profiles(config_dir)

    args.extensions_dir.mkdir(parents=True, exist_ok=True)

    print("Exporting profiles from {}...".format(args.editor))

    for profile in profiles:
        output_file = extension_file(
            profile,
            args.extensions_dir,
        )

        print("  Exporting '{}'...".format(profile))

        result = run_command(
            [
                binary,
                "--list-extensions",
                "--show-versions",
                "--profile",
                profile,
            ]
        )

        extensions = sorted(
            line.strip()
            for line in result.stdout.splitlines()
            if line.strip()
        )

        output_file.write_text(
            "\n".join(extensions) + ("\n" if extensions else ""),
            encoding="utf-8",
        )

        print(
            "    {} extensions -> {}".format(
                len(extensions),
                output_file.name,
            )
        )

    print("Export completed.")


def read_extension_files(extensions_dir):
    if not extensions_dir.is_dir():
        raise RuntimeError(
            "Extensions directory does not exist: {}".format(
                extensions_dir
            )
        )

    extension_files = sorted(extensions_dir.glob("*.txt"))

    if not extension_files:
        raise RuntimeError(
            "No profile extension files found in {}".format(
                extensions_dir
            )
        )

    profiles = {}

    for path in extension_files:
        profile = unquote(path.stem)

        extensions = []
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()

            if line and not line.startswith("#"):
                extensions.append(line)

        profiles[profile] = extensions

    return profiles


def import_profiles(args):
    binary, config_dir = get_editor(args.editor)

    # Read the desired profiles and their extension lists.
    profiles_to_import = read_extension_files(args.extensions_dir)

    # Check existing native profiles before doing anything.
    existing_profiles = set(get_profiles(config_dir))

    requested_profiles = set(profiles_to_import)
    missing_profiles = sorted(
        requested_profiles - existing_profiles,
        key=str.casefold,
    )

    if missing_profiles:
        print(
            "ERROR: The following profiles do not exist in {}:"
            .format(args.editor),
            file=sys.stderr,
        )

        for profile in missing_profiles:
            print("  - {}".format(profile), file=sys.stderr)

        print(
            "\nCreate these profiles manually in the editor, then "
            "run the import again.",
            file=sys.stderr,
        )
        sys.exit(1)

    print("All requested profiles exist.")
    print("Importing extensions into {}...".format(args.editor))

    failed = []

    for profile, extensions in profiles_to_import.items():
        print(
            "\nProfile '{}': {} extensions".format(
                profile,
                len(extensions),
            )
        )

        for extension in extensions:
            print("  Installing {}...".format(extension))

            command = [
                binary,
                "--install-extension",
                extension,
                "--profile",
                profile,
                "--force",
            ]

            result = run_command(command, check=False)

            if result.returncode != 0:
                failed.append((profile, extension))
                print(
                    "    FAILED: {}".format(
                        result.stderr.strip() or result.stdout.strip()
                    ),
                    file=sys.stderr,
                )

    print("\nImport completed.")

    if failed:
        print("\nSome extensions could not be installed:")

        for profile, extension in failed:
            print("  - {}: {}".format(profile, extension))

        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Export and import VS Code/VSCodium native profile "
            "extension lists."
        )
    )

    parser.add_argument(
        "--editor",
        required=True,
        choices=EDITORS.keys(),
        help="Editor installation to use.",
    )

    parser.add_argument(
        "--extensions-dir",
        type=Path,
        default=DEFAULT_EXTENSIONS_DIR,
        help="Directory containing the profile extension lists.",
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
    )

    subparsers.add_parser(
        "list",
        help="List existing native profiles.",
    )

    subparsers.add_parser(
        "export",
        help="Export extensions from all existing profiles.",
    )

    subparsers.add_parser(
        "import",
        help="Import extensions into existing profiles.",
    )

    args = parser.parse_args()

    try:
        if args.command == "list":
            list_profiles(args)
        elif args.command == "export":
            export_profiles(args)
        elif args.command == "import":
            import_profiles(args)

    except (RuntimeError, subprocess.CalledProcessError) as exc:
        print("ERROR: {}".format(exc), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
