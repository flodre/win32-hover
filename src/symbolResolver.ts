import * as vscode from 'vscode';
import * as path from 'node:path';
import { Documentation } from './documentation';

type DefinitionLocation =
    | vscode.Location
    | vscode.LocationLink;

export async function resolveDocumentation(
    candidates: Documentation[],
    document: vscode.TextDocument,
    position: vscode.Position
): Promise<Documentation | undefined> {
    if (candidates.length === 0) {
        return undefined;
    }

    const definitions = await getDefinitions(
        document,
        position
    );

    // Fall back to name-based lookup if no definition is available.
    if (definitions.length === 0) {
        return candidates.length === 1
            ? candidates[0]
            : undefined;
    }

    const headers = new Set(
        definitions.map(definition => {
            const uri = 'targetUri' in definition
                ? definition.targetUri
                : definition.uri;

            return path.posix.basename(uri.path).toLowerCase();
        })
    );

    const matches = candidates.filter(
        candidate => headers.has(candidate.header.toLowerCase())
    );

    console.log('Candidates:', candidates.map(
        candidate => ({
            name: candidate.name,
            header: candidate.header
        })
    ));

    console.log('Definitions:', definitions);
    console.log('Resolved headers:', [...headers]);
    console.log('Matches:', matches.length);

    return matches.length === 1
        ? matches[0]
        : undefined;
}

async function getDefinitions(
    document: vscode.TextDocument,
    position: vscode.Position
): Promise<DefinitionLocation[]> {
    try {
        return await vscode.commands.executeCommand<
            DefinitionLocation[]
        >(
            'vscode.executeDefinitionProvider',
            document.uri,
            position
        ) ?? [];
    } catch (error) {
        console.warn('Definition lookup failed:', error);
        return [];
    }
}