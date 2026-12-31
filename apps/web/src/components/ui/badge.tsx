import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "cn";

const badgeVariants = cva(
  "inline-flex w-fit shrink-0 items-center rounded-md border px-2 py-0.5 text-xs font-medium whitespace-nowrap",
  {
    variants: {
      tone: {
        neutral: "border-border bg-muted text-foreground",
        info: "border-info/20 bg-info-muted text-info",
        warning: "border-warning/20 bg-warning-muted text-warning",
        success: "border-success/20 bg-success-muted text-success",
        danger: "border-destructive/20 bg-destructive-muted text-destructive",
      },
    },
    defaultVariants: {
      tone: "neutral",
    },
  },
);

export type BadgeTone = NonNullable<VariantProps<typeof badgeVariants>["tone"]>;

const STATUS_TONES: Record<string, BadgeTone> = {
  draft: "neutral",
  submitted: "info",
  queued: "info",
  processing: "info",
  in_review: "warning",
  awaiting_commission: "warning",
  decided: "success",
  withdrawn: "danger",
  gecerli: "success",
  hazirlaniyor: "info",
  iptal: "danger",
  gecersiz: "danger",
};

export function statusTone(status: string): BadgeTone {
  return STATUS_TONES[status] ?? "neutral";
}

const DISPOSITION_TONES: Record<string, BadgeTone> = {
  muaf_onerisi: "success",
  ret_onerisi: "danger",
  komisyona_birak: "warning",
};

export function dispositionTone(value: string): BadgeTone {
  return DISPOSITION_TONES[value] ?? "neutral";
}

function Badge({
  className,
  tone = "neutral",
  ...props
}: React.ComponentProps<"span"> & VariantProps<typeof badgeVariants>) {
  return <span data-slot="badge" className={cn(badgeVariants({ tone }), className)} {...props} />;
}

export { Badge, badgeVariants };
