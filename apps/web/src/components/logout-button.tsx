"use client";

import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";

export function LogoutButton() {
  const router = useRouter();
  async function logout() {
    try {
      await api("/auth/logout", { method: "POST" });
    } catch {
      await api("/auth/mock/logout", { method: "POST" }).catch(() => undefined);
    }
    router.push("/login");
    router.refresh();
  }
  return (
    <Button type="button" variant="outline" size="sm" onClick={() => void logout()}>
      Çıkış
    </Button>
  );
}
