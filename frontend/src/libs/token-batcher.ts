export class TokenBatcher {
  private buffer: string[] = [];
  private timerId: ReturnType<typeof setInterval> | null = null;
  private flushFn: (accumulated: string) => void;

  constructor(flushFn: (accumulated: string) => void, private intervalMs: number = 50) {
    this.flushFn = flushFn;
  }

  push(token: string): void {
    this.buffer.push(token);
    if (this.timerId === null) {
      this.timerId = setInterval(() => this.flush(), this.intervalMs);
    }
  }

  flush(): void {
    if (this.buffer.length === 0) return;
    const combined = this.buffer.join("");
    this.buffer = [];
    this.flushFn(combined);
  }

  destroy(): void {
    if (this.timerId !== null) {
      clearInterval(this.timerId);
      this.timerId = null;
    }
    this.flush();
  }
}
