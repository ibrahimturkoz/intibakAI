"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { StatePanel } from "@/components/state-panel";
import { api, errorMessage } from "@/lib/api";
import { homeForRole } from "@/lib/roles";

type Consents = {
  required_for_application: boolean;
  purposes: { pilot_metrics: boolean; notifications: boolean };
};

export function ConsentPanel() {
  const router = useRouter();
  const [data, setData] = useState<Consents | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api<Consents>("/consents")
      .then(setData)
      .catch((err: unknown) => setError(errorMessage(err).text));
  }, []);

  async function save(purpose: "pilot_metrics" | "notifications", granted: boolean) {
    if (busy) return;
    setBusy(true);
    try {
      const next = await api<Consents>("/consents", {
        method: "PUT",
        body: JSON.stringify({ purpose, granted }),
      });
      setData(next);
    } catch (err) {
      setError(errorMessage(err).text);
    } finally {
      setBusy(false);
    }
  }

  async function continueNext() {
    const me = await api<{ role: string }>("/auth/me");
    router.push(homeForRole(me.role));
  }

  if (error) return <StatePanel kind="error" title="Rıza tercihleri yüklenemedi" detail={error} />;
  if (!data) return <StatePanel kind="loading" title="Tercihler yükleniyor" />;

  return (
    <div className="space-y-6">
      <div className="space-y-1">
        <h1 className="page-title">İsteğe bağlı açık rıza</h1>
        <p className="page-lead">
          Açık rıza yalnız anonim pilot ölçümü ve bildirim içindir. Başvuru bu rızaya bağlı
          değildir.
        </p>
      </div>
      <Card>
        <CardContent className="space-y-4">
          <label className="flex items-start gap-2 text-sm">
            <input
              type="checkbox"
              checked={data.purposes.pilot_metrics}
              onChange={(event) => void save("pilot_metrics", event.target.checked)}
            />
            Anonim pilot ölçümüne katılmak istiyorum
          </label>
          <label className="flex items-start gap-2 text-sm">
            <input
              type="checkbox"
              checked={data.purposes.notifications}
              onChange={(event) => void save("notifications", event.target.checked)}
            />
            İsteğe bağlı bildirim almak istiyorum
          </label>
          <div className="flex flex-wrap gap-2">
            <Button type="button" onClick={() => void continueNext()}>
              Başvuruya devam et
            </Button>
            <Button type="button" variant="outline" onClick={() => void continueNext()}>
              Rıza vermeden devam et
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
