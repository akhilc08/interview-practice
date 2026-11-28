// Minimal typing for the claude.ai artifact runtime used by this page.
export interface SampleFn {
  (input: string | { role: "user" | "assistant"; content: string }[], options?: Record<string, unknown>): Promise<{
    text: string;
    truncated: boolean;
  }>;
  limits(): Promise<{ maxPromptBytes: number; images?: { maxCount: number } }>;
}
declare global {
  interface Window {
    claude?: { use(name: "sample"): Promise<SampleFn | null> };
    EXCALIDRAW_ASSET_PATH?: string | string[];
  }
}
