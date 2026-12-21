import type { FileEntry, Permission } from "../types.js";

export class SafeFs {
  constructor(private root: string, private allowed: Permission[]) {}

  private resolve(p: string): string {
    // Simple path guard: no traversal outside root.
    const full = this.root + "/" + p.replace(/^\/+/, "");
    if (!full.startsWith(this.root)) throw new Error("path outside root");
    return full;
  }

  has(perm: Permission): boolean {
    return this.allowed.includes(perm);
  }

  async list(dir: string): Promise<FileEntry[]> {
    if (!this.has("read")) throw new Error("no read permission");
    // Placeholder: real impl uses fs/promises in Node or File System Access API in browser.
    return [{ path: dir, name: dir, isDir: true, size: 0, mtime: Date.now() }];
  }

  async read(path: string): Promise<string> {
    if (!this.has("read")) throw new Error("no read permission");
    return `/* content of ${this.resolve(path)} */`;
  }

  async write(path: string, content: string): Promise<void> {
    if (!this.has("write")) throw new Error("no write permission");
    // Placeholder write.
    void content;
    void this.resolve(path);
  }
}