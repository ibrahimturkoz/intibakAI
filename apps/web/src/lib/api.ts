export class ApiError extends Error {
  status: number;
  reference: string;

  constructor(status: number, reference: string) {
    super("İstek tamamlanamadı");
    this.status = status;
    this.reference = reference;
  }
}

export function apiPath(path: string): string {
  return `/api${path.startsWith("/") ? path : `/${path}`}`;
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body && !headers.has("Content-Type") && !(init.body instanceof Blob)) {
    headers.set("Content-Type", "application/json");
  }
  const response = await fetch(apiPath(path), {
    ...init,
    headers,
    credentials: "include",
  });
  const reference = response.headers.get("x-correlation-id") ?? "yok";
  if (!response.ok) {
    throw new ApiError(response.status, reference);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export async function downloadFile(path: string, filename: string): Promise<void> {
  const response = await fetch(apiPath(path), { credentials: "include" });
  const reference = response.headers.get("x-correlation-id") ?? "yok";
  if (!response.ok) {
    throw new ApiError(response.status, reference);
  }
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

export function errorMessage(error: unknown): { text: string; reference: string } {
  if (error instanceof ApiError) {
    if (error.status === 401) {
      return {
        text: "Oturumunuz sona erdi. Lütfen yeniden giriş yapın.",
        reference: error.reference,
      };
    }
    if (error.status === 403) {
      return { text: "Bu işlem için yetkiniz yok.", reference: error.reference };
    }
    if (error.status === 409) {
      return {
        text: "İşlem şu an yapılamıyor. Sayfayı yenileyip tekrar deneyin.",
        reference: error.reference,
      };
    }
    if (error.status === 429) {
      return {
        text: "Çok fazla istek gönderildi. Lütfen biraz bekleyip yeniden deneyin.",
        reference: error.reference,
      };
    }
    if (error.status === 503) {
      return {
        text: "Sistem yoğun. Başvurunuz kaybolmadı; biraz sonra yeniden deneyin.",
        reference: error.reference,
      };
    }
    return {
      text: "İşlem tamamlanamadı. Biraz sonra yeniden deneyin.",
      reference: error.reference,
    };
  }
  return { text: "Bağlantı kurulamadı. Ağınızı kontrol edip yeniden deneyin.", reference: "yok" };
}
