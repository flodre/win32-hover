# Win32 Hover

Offline Windows API documentation for C and C++ in Visual Studio Code.

Win32 Hover provides documentation directly in the editor when hovering over Windows API symbols. It complements existing language servers such as clangd and Microsoft C/C++ IntelliSense.

## Features

- Fully offline documentation with no external requests.
- Over 63,000 documentation entries covering:
  - Functions and methods
  - Structures
  - Enumerations
  - COM interfaces
- Parameter, return value, and member documentation.
- Header-based symbol resolution using existing definition providers.
- Name-based fallback when no definition is available.
- Three configurable documentation detail levels.
- Direct links to the original Microsoft Learn documentation.

## Usage

Open a C or C++ file and hover over a supported Windows API symbol. The documentation appears alongside the information provided by your existing language server.

No additional configuration is required.

## Requirements

A C/C++ language server, such as clangd or Microsoft C/C++ IntelliSense, is recommended for more accurate symbol resolution but is not required.

The documentation database is bundled with the extension. No internet connection or additional runtime dependencies are required.

## Extension Settings

The extension provides the following setting:

`win32-hover.detailLevel`: Controls the amount of documentation displayed in hovers.

| Value | Description |
|---|---|
| `compact` | Abbreviated descriptions and up to 10 documented parameters or members. |
| `standard` | Full descriptions and up to 30 documented parameters or members. Default. |
| `detailed` | All documented parameters and members, remarks, and library information. |

## Known Limitations

This extension is currently in early development.

- Generic ANSI/Unicode aliases, such as `CreateFile` and `MessageBox`, are not yet explicitly supported.
- Basic Windows data types and typedefs, such as `HANDLE`, `HMODULE`, and `DWORD`, are not covered.
- Individual structure members and enumeration constants are not yet supported as independent hover targets.
- Ambiguous symbols may not display documentation if they cannot be resolved.
- Differences between documented and installed SDK headers may prevent documentation from being displayed.
- Some Markdown and HTML content may not render correctly in the hover window.
- Name-based fallback may produce false-positive matches.

## Documentation Source

The documentation database is generated from the official [Microsoft Windows API documentation repository](https://github.com/MicrosoftDocs/sdk-api).

Current documentation revision:

[`656e9656bfaef34dd29cd7ee9e1146aec17e924c`](https://github.com/MicrosoftDocs/sdk-api/commit/656e9656bfaef34dd29cd7ee9e1146aec17e924c)

The documentation has been extracted, converted into a structured JSON database, indexed, and adapted for display in VS Code.

## Building from Source

### Prerequisites

- Node.js and npm
- Python 3.10 or later
- Git

Clone the `MicrosoftDocs/sdk-api` repository alongside this repository:

```sh
git clone https://github.com/MicrosoftDocs/sdk-api.git ../sdk-api
git -C ../sdk-api checkout 656e9656bfaef34dd29cd7ee9e1146aec17e924c
```

Install the Python dependencies and generate the documentation database:

```sh
python -m pip install PyYAML
python scripts/generate_docs.py ../sdk-api/sdk-api-src/content
```

Install the extension's development dependencies and compile:

```sh
npm ci
npm run compile
```

Open the project in VS Code and press `F5` to launch the Extension Development Host.

To create an installable VSIX package:

```sh
npx @vscode/vsce package
```

## License

The extension's source code is licensed under the MIT License.

The included Microsoft documentation is licensed under the [Creative Commons Attribution 4.0 International License](https://creativecommons.org/licenses/by/4.0/).

Documentation copyright belongs to Microsoft Corporation and its contributors. See `THIRD_PARTY_NOTICES.md` for additional attribution and licensing information.

Win32 Hover is an independent project and is not affiliated with or endorsed by Microsoft.