declare const propertyIdBrand: unique symbol;

/** Branded property tenant id. Illegal to assign a raw string without parsePropertyId. */
export type PropertyId = string & { readonly [propertyIdBrand]: void };

export function parsePropertyId(raw: string): PropertyId {
  const value = raw.trim();
  if (!value) {
    throw new Error("property id must be non-empty");
  }
  return value as PropertyId;
}
