import { cookies } from "next/headers";
import type { SessionUser } from "@/lib/roles";

export type { SessionUser };
export { homeForRole } from "@/lib/roles";

const API_INTERNAL = process.env.API_INTERNAL_URL ?? "http://127.0.0.1:8000";

export async function getSession(): Promise<SessionUser | null> {
  const jar = await cookies();
  const token = jar.get("intibak_access")?.value;
  if (!token) return null;
  try {
    const response = await fetch(`${API_INTERNAL}/auth/me`, {
      headers: { cookie: `intibak_access=${token}` },
      cache: "no-store",
    });
    if (!response.ok) return null;
    return (await response.json()) as SessionUser;
  } catch {
    return null;
  }
}

export async function isDemoMode(): Promise<boolean> {
  try {
    const response = await fetch(`${API_INTERNAL}/auth/config`, {
      cache: "no-store",
      signal: AbortSignal.timeout(2000),
    });
    if (!response.ok) return false;
    const config = (await response.json()) as { demo_mode?: boolean };
    return config.demo_mode === true;
  } catch {
    return false;
  }
}

export async function apiGet<T>(path: string): Promise<T | null> {
  const jar = await cookies();
  const token = jar.get("intibak_access")?.value;
  if (!token) return null;
  const response = await fetch(`${API_INTERNAL}${path}`, {
    headers: { cookie: `intibak_access=${token}` },
    cache: "no-store",
  });
  if (!response.ok) return null;
  return (await response.json()) as T;
}
