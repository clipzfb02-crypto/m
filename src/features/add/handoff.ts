/** Carries a photo taken on the diary screen over to the Add screen, without storing it. */
let waiting: { id: string; file: File } | undefined;

export function handOver(file: File): string {
  waiting = { id: String(Date.now()), file };
  return waiting.id;
}

export const collect = (id: unknown): File | undefined => (waiting?.id === id ? waiting?.file : undefined);
