"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { StatePanel } from "@/components/state-panel";
import { api, errorMessage } from "@/lib/api";

type Notice = {
  status: string;
  title: string;
  body: string;
  legal_basis_label: string;
  approval: string;
};

export function KvkkPanel() {
  const router = useRouter();
  const [notice, setNotice] = useState<Notice | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api<Notice>("/kvkk")
      .then(setNotice)
      .catch((err: unknown) => setError(errorMessage(err).text));
  }, []);

  async function acknowledge() {
    if (busy) return;
    setBusy(true);
    try {
      await api("/kvkk/acknowledge", { method: "POST" });
      router.push("/consent");
    } catch (err) {
      setError(errorMessage(err).text);
    } finally {
      setBusy(false);
    }
  }

  if (error) {
    return <StatePanel kind="error" title="Aydınlatma metni yüklenemedi" detail={error} />;
  }
  if (!notice) {
    return <StatePanel kind="loading" title="Aydınlatma metni yükleniyor" />;
  }
  return (
    <div className="space-y-6">
      <div className="space-y-1">
        <h1 className="page-title">{notice.title}</h1>
        <p className="page-lead">{notice.approval}</p>
      </div>
      <Card>
        <CardContent className="space-y-3">
          <p className="text-sm font-medium">Durum: {notice.status}</p>
          <p className="text-sm">İşleme dayanağı: {notice.legal_basis_label}</p>
          <p className="text-sm">{notice.body}</p>
          <p className="text-sm text-muted-foreground">
            Bu ekran açık rıza değildir. Başvuru, isteğe bağlı rızaya bağlanmaz.
          </p>
          <Button type="button" disabled={busy} onClick={() => void acknowledge()}>
            Metni okudum, devam et
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
