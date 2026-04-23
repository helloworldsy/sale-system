/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Optional absolute API origin (no trailing slash), e.g. https://api.example.com */
  readonly VITE_API_BASE: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
