import * as React from "react";
import { cn } from "cn";
import { fieldClassName } from "@/components/ui/input";

function Textarea({ className, ...props }: React.ComponentProps<"textarea">) {
  return (
    <textarea
      data-slot="textarea"
      className={cn(fieldClassName, "min-h-24 resize-y", className)}
      {...props}
    />
  );
}

export { Textarea };
