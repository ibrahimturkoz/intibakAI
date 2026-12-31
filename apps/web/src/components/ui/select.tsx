import * as React from "react";
import { cn } from "cn";
import { fieldClassName } from "@/components/ui/input";

function Select({ className, ...props }: React.ComponentProps<"select">) {
  return <select data-slot="select" className={cn(fieldClassName, "pr-8", className)} {...props} />;
}

export { Select };
