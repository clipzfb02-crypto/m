import { z } from "zod";
import {
  mealSchema,
  profileSchema,
  savedMealSchema,
  targetsSchema,
  waterSchema,
  weightSchema,
} from "../domain/types";

/** Never change this, even if the app is renamed: old files are recognized by it. */
export const FORMAT = "calorie-diary-backup";
/** Raise this when the file changes in a way an older app would misread. */
export const VERSION = 1;

/** A list in which no two rows share the same key, as in the database. */
const unique = <T extends z.ZodType>(row: T, ...keys: ((value: z.output<T>) => string)[]) =>
  z.array(row).refine((rows) => keys.every((key) => new Set(rows.map(key)).size === rows.length));

export const contentsSchema = z.object({
  format: z.literal(FORMAT),
  version: z.literal(VERSION),
  exportedAt: z.iso.datetime(),
  meals: unique(mealSchema, (meal) => meal.id),
  targets: unique(targetsSchema, (target) => target.effectiveFrom),
  weights: unique(weightSchema, (weight) => weight.id, (weight) => weight.localDate),
  water: unique(waterSchema, (entry) => entry.id),
  savedMeals: unique(savedMealSchema, (saved) => saved.id),
  profile: profileSchema.nullable(),
});
export type Contents = z.infer<typeof contentsSchema>;

const IMAGE_TYPE = /^image\/[\w.+-]+$/;
const encodedPhotoSchema = z.object({
  id: z.string().min(1),
  type: z.union([z.literal(""), z.string().regex(IMAGE_TYPE)]),
  data: z.string(),
});

// The file is one JSON document laid out so it can be written and read a line at a time:
// everything except photos is on the first line, then each photo has a line of its own.
// That way hundreds of photos are never all in memory as text.
const PHOTOS_OPEN = ',"photos":[';
const PHOTOS_CLOSE = "]}";

export const firstLine = (contents: Contents) => `${JSON.stringify(contents).slice(0, -1)}${PHOTOS_OPEN}\n`;
export const lastLine = `${PHOTOS_CLOSE}\n`;

/** A multiple of 3, so the encoded pieces can be joined. */
const CHUNK = 24_576;

export async function encodePhoto(id: string, blob: Blob): Promise<string> {
  const bytes = new Uint8Array(await blob.arrayBuffer());
  let data = "";
  for (let start = 0; start < bytes.length; start += CHUNK) {
    data += btoa(String.fromCharCode(...bytes.subarray(start, start + CHUNK)));
  }
  return JSON.stringify({ id, type: IMAGE_TYPE.test(blob.type) ? blob.type : "", data });
}

function decodePhoto(value: unknown): { id: string; blob: Blob } {
  const { id, type, data } = encodedPhotoSchema.parse(value);
  const text = atob(data);
  const bytes = new Uint8Array(text.length);
  for (let i = 0; i < text.length; i += 1) bytes[i] = text.charCodeAt(i);
  return { id, blob: new Blob([bytes], { type }) };
}

async function* linesOf(file: Blob): AsyncGenerator<string> {
  const reader = file.stream().getReader();
  const decoder = new TextDecoder();
  let parts: string[] = [];
  for (;;) {
    const { done, value } = await reader.read();
    const pieces = (done ? decoder.decode() : decoder.decode(value, { stream: true })).split("\n");
    const rest = pieces.pop() ?? "";
    for (const piece of pieces) {
      yield [...parts, piece].join("").trimEnd();
      parts = [];
    }
    parts.push(rest);
    if (done) break;
  }
  yield parts.join("").trimEnd();
}

interface RawBackup {
  contents: unknown;
  photos: { id: string; blob: Blob }[];
}

/** Splits a file into its parts. Throws if it is incomplete. Stops before the photos when `skipPhotos` says so. */
export async function parseFile(file: Blob, skipPhotos: (contents: unknown) => boolean): Promise<RawBackup> {
  const lines = linesOf(file);
  const first = (await lines.next()).value ?? "";
  if (!first.endsWith(PHOTOS_OPEN)) {
    // Someone has reformatted the file. It is still valid JSON, so read it in one go.
    const contents = JSON.parse(await file.text()) as { photos?: unknown };
    if (skipPhotos(contents)) return { contents, photos: [] };
    return { contents, photos: z.array(z.unknown()).parse(contents.photos).map(decodePhoto) };
  }
  const contents: unknown = JSON.parse(first + PHOTOS_CLOSE);
  const photos: RawBackup["photos"] = [];
  let lastPause = performance.now();
  if (skipPhotos(contents)) return { contents, photos };
  for await (const line of lines) {
    if (line === PHOTOS_CLOSE) return { contents, photos };
    photos.push(decodePhoto(JSON.parse(line.replace(/,$/, ""))));
    // Let the screen respond between photos.
    if (performance.now() - lastPause > 30) {
      await new Promise((resolve) => setTimeout(resolve));
      lastPause = performance.now();
    }
  }
  throw new SyntaxError("The file ends too early");
}
