const SESSION_SECONDS = 8 * 60 * 60;
const encoder = new TextEncoder();

function toHex(bytes: ArrayBuffer): string {
  return Array.from(new Uint8Array(bytes), (byte) => byte.toString(16).padStart(2, "0")).join("");
}

async function signingKey(): Promise<CryptoKey | null> {
  const secret = process.env.ADMIN_SESSION_SECRET || process.env.ADMIN_PASSWORD;
  if (!secret) return null;
  return crypto.subtle.importKey(
    "raw",
    encoder.encode(secret),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign", "verify"],
  );
}

export async function createAdminSession(): Promise<string | null> {
  const key = await signingKey();
  if (!key) return null;
  const expiry = Math.floor(Date.now() / 1000) + SESSION_SECONDS;
  const signature = await crypto.subtle.sign("HMAC", key, encoder.encode(String(expiry)));
  return `${expiry}.${toHex(signature)}`;
}

export async function verifyAdminSession(token: string | undefined): Promise<boolean> {
  if (!token) return false;
  const [expiryText, signature] = token.split(".");
  const expiry = Number(expiryText);
  const now = Math.floor(Date.now() / 1000);
  if (!Number.isInteger(expiry) || expiry <= now || expiry > now + SESSION_SECONDS + 60) return false;
  if (!/^[a-f0-9]{64}$/i.test(signature ?? "")) return false;
  const key = await signingKey();
  if (!key) return false;
  const signatureBytes = Uint8Array.from(
    (signature.match(/.{2}/g) ?? []).map((pair) => Number.parseInt(pair, 16)),
  );
  return crypto.subtle.verify("HMAC", key, signatureBytes, encoder.encode(expiryText));
}

export { SESSION_SECONDS };
