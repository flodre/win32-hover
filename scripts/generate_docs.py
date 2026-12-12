import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import yaml


DOCUMENT_KINDS = {
    "nf": "function",
    "ns": "struct",
    "ne": "enum",
    "nn": "interface",
}


def split_document(content: str) -> tuple[str, str]:
    """Split a document into YAML front matter and Markdown body."""

    pattern = re.compile(
        r"\A---[ \t]*\r?\n(.*?)^---[ \t]*\r?\n",
        re.MULTILINE | re.DOTALL,
    )

    match = pattern.match(content)

    if match is None:
        raise ValueError("Invalid or missing YAML front matter")

    return match.group(1), content[match.end():]


def parse_document(path: Path) -> tuple[dict, str]:
    """Read a documentation file and parse its metadata."""

    content = path.read_text(encoding="utf-8-sig")
    front_matter, body = split_document(content)

    metadata = yaml.load(
        front_matter,
        Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader),
    )

    if not isinstance(metadata, dict):
        raise ValueError("Invalid YAML metadata")

    return metadata, body


def as_list(value) -> list:
    """Normalize scalar and list metadata values."""

    if value is None:
        return []

    if isinstance(value, list):
        return value

    return [value]


def extract_symbol(uid: str, header: str) -> dict:
    """Extract symbol identity from a documentation UID."""

    uid_prefix, separator, remainder = uid.partition(":")

    if not separator or uid_prefix.upper() not in {
        "NF", "NS", "NE", "NN"
    }:
        raise ValueError(f"Unexpected UID prefix: {uid}")

    header_prefix = f"{Path(header).stem}."

    if not remainder.casefold().startswith(
        header_prefix.casefold()
    ):
        raise ValueError(f"Unexpected UID header: {uid}")

    qualified_name = remainder[len(header_prefix):]

    # Remove documentation-specific suffixes.
    qualified_name = re.sub(r"~r\d+$", "", qualified_name)

    # Separate overload information.
    overload = None

    if "(" in qualified_name:
        qualified_name, overload = qualified_name.split("(", 1)
        overload = overload.removesuffix(")")

    parts = qualified_name.replace("::", ".").split(".")

    if not parts[-1]:
        raise ValueError(f"Empty symbol name: {uid}")

    return {
        "name": parts[-1],
        "scope": parts[:-1],
        "overload": overload,
    }


def extract_title_name(title: str) -> str | None:
    """Extract an unqualified symbol name from a title."""

    title = title.strip().removeprefix("The ")

    match = re.match(r"[^\s(]+", title)

    if not match:
        return None

    qualified_name = match.group().replace("::", ".")
    return qualified_name.split(".")[-1]


def is_identifier(name: str) -> bool:
    """Check whether a name is a simple C/C++ identifier."""

    return re.fullmatch(
        r"[a-zA-Z_][a-zA-Z0-9_]*", name
    ) is not None


def extract_sections(body: str) -> dict[str, str]:
    """Extract Microsoft-specific Markdown sections."""

    pattern = re.compile(
        r"^##[ \t]+(.+?)[ \t]*$",
        re.MULTILINE,
    )

    matches = list(pattern.finditer(body))
    sections = {}

    for i, match in enumerate(matches):
        heading = match.group(1).strip()

        if not heading.startswith("-"):
            continue

        name = heading[1:].lower()

        start = match.end()
        end = (
            matches[i + 1].start()
            if i + 1 < len(matches)
            else len(body)
        )

        sections[name] = body[start:end].strip()

    return sections


def extract_entries(body: str, tag: str) -> list[dict]:
    """Extract entries such as parameters or fields."""

    pattern = re.compile(
        rf"^###[ \t]+-{re.escape(tag)}[ \t]+(\S+)([^\r\n]*)$",
        re.MULTILINE,
    )

    matches = list(pattern.finditer(body))
    entries = []

    for i, match in enumerate(matches):
        name = match.group(1)
        annotation = match.group(2).strip()

        start = match.end()
        end = (
            matches[i + 1].start()
            if i + 1 < len(matches)
            else len(body)
        )

        entries.append({
            "name": name,
            "annotation": annotation,
            "description": body[start:end].strip(),
        })

    return entries


def extract_parameters(body: str) -> list[dict]:
    """Extract function parameter documentation."""

    return extract_entries(body, "param")


def extract_fields(body: str) -> list[dict]:
    """Extract structure or enumeration field documentation."""

    return extract_entries(body, "field")


def make_url(path: Path, root: Path) -> str:
    """Construct the Microsoft Learn documentation URL."""

    relative = path.relative_to(root).with_suffix("")

    return (
        "https://learn.microsoft.com/en-us/windows/win32/api/"
        + relative.as_posix()
    )


def parse_common(
    metadata: dict,
    sections: dict[str, str],
    path: Path,
    root: Path,
) -> tuple[str, dict]:
    """Extract properties shared by all documentation kinds."""

    uid = metadata.get("UID") or metadata.get("uid")

    if not uid:
        raise ValueError("Missing UID")

    header = metadata["req.header"]
    symbol = extract_symbol(uid, header)

    document = {
        "name": symbol["name"],
        "scope": symbol["scope"],
        "overload": symbol["overload"],

        "title": metadata.get("title") or symbol["name"],
        "header": header,
        "apiTypes": as_list(metadata.get("api_type")),
        "library": metadata.get("req.lib"),
        "dll": metadata.get("req.dll"),

        "description": (
            sections.get("description")
            or metadata.get("description")
            or ""
        ),

        "remarks": sections.get("remarks"),
        "url": make_url(path, root),
    }

    return uid, document


def parse_api_document(
    path: Path,
    root: Path,
) -> tuple[str, dict]:
    """Convert an SDK Markdown file into a documentation object."""

    prefix = path.name.split("-", 1)[0]
    kind = DOCUMENT_KINDS[prefix]

    metadata, body = parse_document(path)
    sections = extract_sections(body)

    uid, document = parse_common(
        metadata, sections, path, root
    )

    # The filename determines the documentation kind.
    # Preserve the original UID even if its prefix disagrees.
    if uid.partition(":")[0].casefold() != prefix:
        print(
            f"Warning: UID prefix mismatch: {path.name}: {uid}"
        )

    if kind == "function":
        if document["scope"]:
            kind = "method"

        document["parameters"] = extract_parameters(
            sections.get("parameters", "")
        )

        document["returns"] = sections.get(
            "returns",
            sections.get("return"),
        )

    elif kind == "struct":
        document["fields"] = extract_fields(
            sections.get("struct-fields", "")
        )

    elif kind == "enum":
        document["fields"] = extract_fields(
            sections.get("enum-fields", "")
        )

    elif kind == "interface":
        document["inheritance"] = sections.get("inheritance")

    document["kind"] = kind

    # Remove absent optional values.
    document = {
        key: value
        for key, value in document.items()
        if value is not None
    }

    return uid, document


def add_index_entry(
    index: dict,
    name: str | None,
    uid: str,
    source: str,
) -> None:
    """Register a symbol name as a lookup candidate."""

    if not name or not is_identifier(name):
        return

    candidates = index[name]

    # Merge sources if the same UID is already registered.
    for candidate in candidates:
        if candidate["uid"] == uid:
            if source not in candidate["sources"]:
                candidate["sources"].append(source)
            return

    candidates.append({
        "uid": uid,
        "sources": [source],
    })


def generate(root: Path, output: Path) -> None:
    documents = {}
    index = defaultdict(list)

    files = sorted(
        path
        for prefix in DOCUMENT_KINDS
        for path in root.rglob(f"{prefix}-*.md")
    )

    errors = []

    print(f"Found {len(files)} documentation files")

    for i, path in enumerate(files, start=1):
        try:
            uid, document = parse_api_document(path, root)

            if uid in documents:
                raise ValueError(f"Duplicate UID: {uid}")

            documents[uid] = document

            add_index_entry(
                index,
                document["name"],
                uid,
                "uid",
            )

            add_index_entry(
                index,
                extract_title_name(document["title"]),
                uid,
                "title",
            )

        except Exception as error:
            errors.append((path, str(error)))

        if i % 1000 == 0:
            print(
                f"Processed {i}/{len(files)} files",
                flush=True,
            )

    database = {
        "schemaVersion": 2,
        "documents": documents,
        "index": dict(index),
    }

    output.parent.mkdir(parents=True, exist_ok=True)

    with output.open("w", encoding="utf-8") as file:
        json.dump(
            database,
            file,
            ensure_ascii=False,
            indent=2,
        )

    ambiguous = sum(
        len(candidates) > 1
        for candidates in index.values()
    )

    kind_counts = Counter(
        document["kind"]
        for document in documents.values()
    )

    print("\nGeneration completed")
    print("-" * 50)
    print(f"Documents:        {len(documents)}")
    print(f"Index keys:       {len(index)}")
    print(f"Ambiguous keys:   {ambiguous}")
    print(f"Failed files:     {len(errors)}")
    print(f"Output size:      {output.stat().st_size / 2**20:.2f} MiB")
    print(f"Output:           {output}")

    print("\nDocuments by kind:")

    for kind, count in sorted(kind_counts.items()):
        print(f"  {kind:<15} {count:>8}")

    for path, error in errors[:20]:
        print(f"\nFailed: {path.name}")
        print(f"Reason: {error}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate the Win32 documentation database."
    )

    parser.add_argument("root", type=Path)

    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("data/sdk-api.json"),
    )

    args = parser.parse_args()

    if not args.root.is_dir():
        parser.error(f"Directory does not exist: {args.root}")

    generate(args.root, args.output)