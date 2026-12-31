import * as React from "react";
import { cn } from "cn";

function Label({ className, ...props }: React.ComponentProps<"label">) {
  return (
    <label data-slot="label" className={cn("field-label text-foreground", className)} {...props} />
  );
}

export { Label };
