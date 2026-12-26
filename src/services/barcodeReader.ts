import type { BarcodeDetector as Detector } from "barcode-detector/ponyfill";

const FORMATS = ["ean_13", "ean_8", "upc_a", "upc_e"] as const;

export interface BarcodeReader {
  /** The digits of a barcode in the current picture, if there is one. Not checked yet. */
  read(video: HTMLVideoElement): Promise<string | undefined>;
}

async function browserDetector(): Promise<Detector | undefined> {
  const Native = (globalThis as { BarcodeDetector?: typeof Detector }).BarcodeDetector;
  try {
    const supported = (await Native?.getSupportedFormats()) ?? [];
    if (Native && FORMATS.every((format) => supported.includes(format))) return new Native({ formats: [...FORMATS] });
  } catch {
    // Some browsers have the feature but no working service behind it.
  }
  return undefined;
}

async function bundledDetector(): Promise<Detector> {
  const [{ BarcodeDetector, prepareZXingModule }, { default: wasmUrl }] = await Promise.all([
    import("barcode-detector/ponyfill"),
    import("zxing-wasm/reader/zxing_reader.wasm?url"),
  ]);
  // Without this, the library downloads its WebAssembly file from another company's server.
  await prepareZXingModule({ overrides: { locateFile: () => wasmUrl }, fireImmediately: true });
  return new BarcodeDetector({ formats: [...FORMATS] });
}

/** Rejects if no reader can be loaded, for example when offline. */
export async function createBarcodeReader(): Promise<BarcodeReader> {
  const native = await browserDetector();
  let detector = native ?? (await bundledDetector());
  return {
    async read(video) {
      try {
        return (await detector.detect(video))[0]?.rawValue;
      } catch (error) {
        if (detector !== native) throw error;
        detector = await bundledDetector();
        return undefined;
      }
    },
  };
}
