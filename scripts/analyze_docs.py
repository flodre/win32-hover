import argparse
import re
from collections import Counter, defaultdict
from pathlib import Path

import yaml


def split_document(content: str) -> tuple[str, str]:
    """Split a document into YAML front matter and Markdown body."""
    parts = content.split("---", 2)

    if len(parts) != 3 or parts[0].strip():
        raise ValueError("Invalid or missing YAML front matter")

    return parts[1], parts[2]


def parse_document(path: Path) -> tuple[dict, str]:
    """Read a documentation file and parse its metadata."""
    content = path.read_text(encoding="utf-8-sig")
    front_matter, body = split_document(content)

    metadata = yaml.safe_load(front_matter)

    if not isinstance(metadata, dict):
        raise ValueError("Invalid YAML metadata")

    return metadata, body


def extract_sections(body: str) -> list[str]:
    """Extract Microsoft-specific top-level section names."""
    return re.findall(
        r"^##\s+-([\w-]+)\s*$",
        body,
        flags=re.MULTILINE,
    )


def as_list(value) -> list:
    """Normalize scalar and list metadata values."""
    if value is None:
        return []

    if isinstance(value, list):
        return value

    return [value]


def print_counter(title: str, counter: Counter) -> None:
    print(f"\n{title}")
    print("-" * 60)

    for name, count in counter.most_common():
        print(f"{str(name):<45} {count:>8}")


def analyze(root: Path) -> None:
    files = sorted(root.rglob("nf-*.md"))

    metadata_fields = Counter()
    api_types = Counter()
    sections = Counter()

    api_names = defaultdict(list)
    errors = []

    for path in files:
        try:
            metadata, body = parse_document(path)
        except (ValueError, OSError, UnicodeError, yaml.YAMLError) as error:
            errors.append((path, str(error)))
            continue

        metadata_fields.update(metadata.keys())

        api_types.update(
            str(value) for value in as_list(metadata.get("api_type"))
        )

        sections.update(set(extract_sections(body)))

        for name in set(as_list(metadata.get("api_name"))):
            api_names[str(name)].append(path)

    duplicates = {
        name: paths
        for name, paths in api_names.items()
        if len(paths) > 1
    }

    print("\nGeneral statistics")
    print("-" * 60)
    print(f"Total files:          {len(files)}")
    print(f"Parsed successfully:  {len(files) - len(errors)}")
    print(f"Failed:               {len(errors)}")
    print(f"Unique API names:     {len(api_names)}")
    print(f"Duplicate API names:  {len(duplicates)}")

    print_counter("YAML metadata fields", metadata_fields)
    print_counter("API types", api_types)
    print_counter("Markdown sections", sections)

    print("\nDuplicate API names (first 20)")
    print("-" * 60)

    for name, paths in sorted(duplicates.items())[:20]:
        print(f"\n{name} ({len(paths)} files)")

        for path in paths:
            print(f"  {path.relative_to(root)}")

    print("\nParsing errors (first 20)")
    print("-" * 60)

    for path, error in errors[:20]:
        print(f"{path.relative_to(root)}: {error}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Analyze Microsoft Windows SDK documentation."
    )

    parser.add_argument(
        "root",
        type=Path,
        help="Path to sdk-api-src/content",
    )

    args = parser.parse_args()

    if not args.root.is_dir():
        parser.error(f"Directory does not exist: {args.root}")

    analyze(args.root)


if __name__ == "__main__":
    main()
