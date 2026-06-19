import * as React from "react";
import { cn } from "@/libs/utils";

export interface CheckboxProps
  extends Omit<React.InputHTMLAttributes<HTMLInputElement>, "checked" | "onChange"> {
  checked?: boolean | "indeterminate";
  onCheckedChange?: (checked: boolean) => void;
}

export const Checkbox = React.forwardRef<HTMLInputElement, CheckboxProps>(
  ({ className, checked, onCheckedChange, ...props }, ref) => {
    const localRef = React.useRef<HTMLInputElement>(null);
    React.useImperativeHandle(ref, () => localRef.current!);

    React.useEffect(() => {
      if (localRef.current) {
        localRef.current.indeterminate = checked === "indeterminate";
      }
    }, [checked]);

    return (
      <input
        type="checkbox"
        ref={localRef}
        checked={checked === true}
        onChange={(e) => onCheckedChange?.(e.target.checked)}
        className={cn(
          "peer h-4.5 w-4.5 shrink-0 rounded border border-border/50 bg-card focus-visible:outline-none disabled:cursor-not-allowed disabled:opacity-50 accent-primary cursor-pointer transition-all",
          className
        )}
        {...props}
      />
    );
  }
);
Checkbox.displayName = "Checkbox";
