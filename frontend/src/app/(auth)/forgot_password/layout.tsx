"use client";

import { Bird } from "lucide-react";

export default function ForgotPasswordLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="flex min-h-svh w-full items-center justify-center">
      <div className="flex flex-col gap-6 w-full max-w-sm p-6">
        <div className="flex justify-center">
          <a href="#" className="flex items-center gap-2 font-medium">
            <div className="bg-primary text-primary-foreground flex size-7 items-center justify-center rounded-lg">
              <Bird className="size-4" />
            </div>
            EnlesWiki
          </a>
        </div>
        {children}
      </div>
    </div>
  );
}
