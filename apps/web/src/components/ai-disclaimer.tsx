import { AI_DISCLAIMER } from "@/lib/copy";

export function AiDisclaimer() {
  return (
    <p
      role="note"
      className="rounded-lg border border-border bg-muted px-3 py-2 text-sm font-medium"
    >
      {AI_DISCLAIMER}
    </p>
  );
}
