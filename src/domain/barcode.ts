/** Checks the last digit, which every retail barcode calculates from the others. */
function hasValidCheckDigit(code: string): boolean {
  const digits = Array.from(code, Number).reverse();
  const sum = digits.reduce((total, digit, i) => total + digit * (i % 2 === 0 ? 1 : 3), 0);
  return sum % 10 === 0;
}

/** Turns the short 8-digit UPC-E form into the 12-digit UPC-A it stands for. */
export function expandUpcE(code: string): string | undefined {
  const match = /^([01])(\d)(\d)(\d)(\d)(\d)(\d)(\d)$/.exec(code);
  if (!match) return undefined;
  const [, system, a, b, c, d, e, last, check] = match;
  const body =
    Number(last) <= 2 ? `${a}${b}${last}0000${c}${d}${e}`
    : last === "3" ? `${a}${b}${c}00000${d}${e}`
    : last === "4" ? `${a}${b}${c}${d}00000${e}`
    : `${a}${b}${c}${d}${e}0000${last}`;
  const expanded = `${system}${body}${check}`;
  return hasValidCheckDigit(expanded) ? expanded : undefined;
}

/**
 * Reads EAN-13, EAN-8, UPC-A or UPC-E, typed or scanned. Returns 13 digits, or 8 for
 * EAN-8, so each product has one number. Returns undefined if a digit must be wrong.
 */
export function normalizeBarcode(text: string): string | undefined {
  const code = text.replace(/[\s-]/g, "");
  if (!/^(\d{8}|\d{12}|\d{13})$/.test(code)) return undefined;
  if (code.length === 8) {
    const ean8 = hasValidCheckDigit(code) ? code : undefined;
    const upcA = expandUpcE(code);
    const fromUpcE = upcA && `0${upcA}`;
    // Eight digits can fit both. EAN-8 numbers starting with 0 are only used inside shops.
    return code.startsWith("0") ? (fromUpcE ?? ean8) : (ean8 ?? fromUpcE);
  }
  return hasValidCheckDigit(code) ? code.padStart(13, "0") : undefined;
}
