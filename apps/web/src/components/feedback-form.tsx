"use client";

import { FormEvent, useState } from "react";
import { Button } from "@/components/ui/button";
import { api, errorMessage } from "@/lib/api";

export function FeedbackForm({ page }: { page: string }) {
  const [open, setOpen] = useState(false);
  const [message, setMessage] = useState("");
  const [status, setStatus] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (busy) return;
    setBusy(true);
    try {
      await api("/feedback", { method: "POST", body: JSON.stringify({ message, page }) });
      setStatus("Geri bildiriminiz alındı. Teşekkür ederiz.");
      setMessage("");
    } catch (error) {
      const mapped = errorMessage(error);
      setStatus(`${mapped.text} Destek kodu: ${mapped.reference}`);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <Button type="button" variant="outline" size="sm" onClick={() => setOpen((value) => !value)}>
        Geri bildirim
      </Button>
      {open ? (
        <form className="mt-3 space-y-2" onSubmit={onSubmit}>
          <label className="block text-sm font-medium" htmlFor="feedback-message">
            Görüşünüz
          </label>
          <textarea
            id="feedback-message"
            className="min-h-24 w-full rounded-lg border border-input bg-background p-2 text-sm"
            value={message}
            onChange={(event) => setMessage(event.target.value)}
            required
            minLength={4}
            maxLength={2000}
          />
          <Button type="submit" disabled={busy}>
            {busy ? "Gönderiliyor…" : "Gönder"}
          </Button>
          {status ? <p className="text-sm">{status}</p> : null}
        </form>
      ) : null}
    </div>
  );
}
