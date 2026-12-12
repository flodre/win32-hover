import * as vscode from 'vscode';
import {
    Documentation,
    DocumentationEntry
} from './documentation';

export type DetailLevel =
    | 'compact'
    | 'standard'
    | 'detailed';

interface RenderOptions {
    compactText: boolean;
    maxEntries: number;
    showRemarks: boolean;
    showLibrary: boolean;
}

const RENDER_OPTIONS: Record<DetailLevel, RenderOptions> = {
    compact: {
        compactText: true,
        maxEntries: 10,
        showRemarks: false,
        showLibrary: false,
    },
    standard: {
        compactText: false,
        maxEntries: 30,
        showRemarks: false,
        showLibrary: false,
    },
    detailed: {
        compactText: false,
        maxEntries: Infinity,
        showRemarks: true,
        showLibrary: true,
    },
};

export function renderDocumentation(
    doc: Documentation,
    detailLevel: DetailLevel
): vscode.MarkdownString {
    const options = RENDER_OPTIONS[detailLevel];
    const markdown = new vscode.MarkdownString();

    markdown.appendMarkdown(`### ${doc.name}\n\n`);
    markdown.appendMarkdown(
        `${doc.kind} · \`${doc.header}\`\n\n`
    );

    if (options.showLibrary) {
        if (doc.library) {
            markdown.appendMarkdown(
                `Library: \`${doc.library}\`\n\n`
            );
        }

        if (doc.dll) {
            markdown.appendMarkdown(
                `DLL: \`${doc.dll}\`\n\n`
            );
        }
    }

    appendDescription(markdown, doc.description, options);

    switch (doc.kind) {
        case 'function':
        case 'method':
            appendEntries(
                markdown,
                'Parameters',
                doc.parameters,
                options
            );

            if (doc.returns) {
                markdown.appendMarkdown('**Return value**\n\n');
                appendDescription(markdown, doc.returns, options);
            }

            break;

        case 'struct':
            appendEntries(
                markdown,
                'Members',
                doc.fields,
                options
            );
            break;

        case 'enum':
            appendEntries(
                markdown,
                'Constants',
                doc.fields,
                options
            );
            break;

        case 'interface':
            if (doc.inheritance) {
                markdown.appendMarkdown('**Inheritance**\n\n');
                appendDescription(
                    markdown,
                    doc.inheritance,
                    options
                );
            }
            break;
    }

    if (options.showRemarks && doc.remarks) {
        markdown.appendMarkdown('**Remarks**\n\n');
        markdown.appendMarkdown(`${doc.remarks}\n\n`);
    }

    markdown.appendMarkdown(
        `---\n\n` +
        `[Microsoft Learn](${doc.url}) · Microsoft and contributors · ` +
        `[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · ` +
        `Adapted for Win32 Hover`
    );

    return markdown;
}

function appendDescription(
    markdown: vscode.MarkdownString,
    description: string,
    options: RenderOptions
): void {
    const text = options.compactText
        ? firstParagraph(description)
        : description;

    markdown.appendMarkdown(`${text}\n\n`);
}

function appendEntries(
    markdown: vscode.MarkdownString,
    heading: string,
    entries: DocumentationEntry[],
    options: RenderOptions
): void {
    if (entries.length === 0) {
        return;
    }

    markdown.appendMarkdown(`**${heading}**\n\n`);

    for (const entry of entries.slice(0, options.maxEntries)) {
        markdown.appendMarkdown(
            `**\`${entry.name}\`** ${entry.annotation}\n\n`
        );

        appendDescription(
            markdown,
            entry.description,
            options
        );
    }

    const remaining = entries.length - options.maxEntries;

    if (remaining > 0) {
        markdown.appendMarkdown(
            `*${remaining} additional entries omitted.*\n\n`
        );
    }
}

function firstParagraph(text: string): string {
    const paragraphs = text.trim().split(/\r?\n\s*\r?\n/);

    return paragraphs.length > 1
        ? `${paragraphs[0]} …`
        : paragraphs[0];
}