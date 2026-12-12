import * as vscode from 'vscode';
import { DocumentationStore } from './documentation';
import { Win32HoverProvider } from './hoverProvider';

export async function activate(
    context: vscode.ExtensionContext
) {
    const path = context.asAbsolutePath('data/sdk-api.json');

    const start = performance.now();

    const store = await DocumentationStore.load(path);

    console.log(
        `Documentation loaded in ${
            (performance.now() - start).toFixed(2)
        } ms`
    );

    const provider = new Win32HoverProvider(store);

    context.subscriptions.push(
        vscode.languages.registerHoverProvider(
            ['c', 'cpp'],
            provider
        )
    );
}

export function deactivate() {}