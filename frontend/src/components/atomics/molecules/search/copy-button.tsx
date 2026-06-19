"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { toast } from "sonner";
import { Copy, ClipboardCheck } from "lucide-react";

export default function CopyButton({ code }: { code: string }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    await navigator.clipboard.writeText(code);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
    toast.success("Copied to clipboard!");
  };

  return (
    <Button
      onClick={handleCopy}
      className="bg-transparent hover:bg-transparent cursor-pointer"
      aria-label="Copy code"
      size="sm"
    >
      {copied ? (
        <ClipboardCheck style={{ color: "white" }} />
      ) : (
        <Copy style={{ color: "white" }} />
      )}
    </Button>
  );
}
