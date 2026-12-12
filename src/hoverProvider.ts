import * as vscode from 'vscode';
import { DocumentationStore } from './documentation';
import {
    DetailLevel,
    renderDocumentation
} from './documentationRenderer';
import { resolveDocumentation } from './symbolResolver';

export class Win32HoverProvider implements vscode.HoverProvider {
    constructor(
        private readonly store: DocumentationStore
    ) {}

    async provideHover(
        document: vscode.TextDocument,
        position: vscode.Position,
        token: vscode.CancellationToken
    ): Promise<vscode.Hover | undefined> {
        const range = document.getWordRangeAtPosition(
            position,
            /[a-zA-Z_][a-zA-Z0-9_]*/
        );

        if (!range) {
            return undefined;
        }

        const name = document.getText(range);
        const candidates = this.store.lookup(name);

        const documentation = await resolveDocumentation(
            candidates,
            document,
            position
        );

        if (!documentation || token.isCancellationRequested) {
            return undefined;
        }

        const config = vscode.workspace.getConfiguration(
            'win32-hover',
            document.uri
        );

        const detailLevel = config.get<DetailLevel>(
            'detailLevel',
            'standard'
        );

        const markdown = renderDocumentation(
            documentation,
            detailLevel
        );

        return new vscode.Hover(markdown, range);
    }
}