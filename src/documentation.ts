import * as fs from 'node:fs/promises';

export interface DocumentationEntry {
    name: string;
    annotation: string;
    description: string;
}

export interface BaseDocumentation {
    name: string;
    scope: string[];

    title: string;
    header: string;
    apiTypes: string[];

    library?: string;
    dll?: string;

    description: string;
    remarks?: string;
    url: string;
}

export interface FunctionDocumentation
    extends BaseDocumentation {
    kind: 'function' | 'method';
    overload?: string;
    parameters: DocumentationEntry[];
    returns?: string;
}

export interface StructDocumentation
    extends BaseDocumentation {
    kind: 'struct';
    fields: DocumentationEntry[];
}

export interface EnumDocumentation
    extends BaseDocumentation {
    kind: 'enum';
    fields: DocumentationEntry[];
}

export interface InterfaceDocumentation
    extends BaseDocumentation {
    kind: 'interface';
    inheritance?: string;
}

export type Documentation =
    | FunctionDocumentation
    | StructDocumentation
    | EnumDocumentation
    | InterfaceDocumentation;

export interface IndexEntry {
    uid: string;
    sources: string[];
}

interface DocumentationDatabase {
    schemaVersion: number;
    documents: Record<string, Documentation>;
    index: Record<string, IndexEntry[]>;
}

export class DocumentationStore {
    private constructor(
        private readonly database: DocumentationDatabase
    ) {}

    static async load(path: string): Promise<DocumentationStore> {
        const content = await fs.readFile(path, 'utf8');
        const database = JSON.parse(content) as DocumentationDatabase;
        if (database.schemaVersion !== 2) {
            throw new Error(
                `Unsupported schema version: ${database.schemaVersion}`
            );
        }

        return new DocumentationStore(database);
    }

    lookup(name: string): Documentation[] {
        const candidates = Object.hasOwn(this.database.index, name)
            ? this.database.index[name]
            : [];

        return candidates.map(
            candidate => this.database.documents[candidate.uid]
        );
    }
}