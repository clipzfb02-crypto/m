import { barcodeResponseSchema, type BarcodeResponse } from "../../shared/foods";
import { callApi } from "./estimates";

export const lookUpProduct = async (code: string, signal: AbortSignal): Promise<BarcodeResponse> =>
  barcodeResponseSchema.parse(await callApi(`/api/barcode/${code}`, { signal }));
