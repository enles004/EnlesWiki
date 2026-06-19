"use client";

import { Switch } from "@/components/ui/switch";

export function SectionHeader({ title, description }: { title: React.ReactNode; description: string }) {
  return (
    <div className="mb-6">
      <h2 className="text-base font-semibold tracking-tight">{title}</h2>
      <p className="text-[13px] text-muted-foreground mt-0.5">{description}</p>
    </div>
  );
}

export function SettingCard({ title, description, children }: { title: string; description?: string; children: React.ReactNode }) {
  return (
    <div className="rounded-xl border border-border/40 bg-card/50 p-4">
      <div className="mb-3">
        <div className="text-[13px] font-medium">{title}</div>
        {description && <div className="text-[12px] text-muted-foreground mt-0.5">{description}</div>}
      </div>
      {children}
    </div>
  );
}

export function SettingGroup({ title, description, children }: { title: string; description: string; children: React.ReactNode }) {
  return (
    <div className="space-y-2.5">
      <div>
        <div className="text-[13px] font-medium">{title}</div>
        <div className="text-[12px] text-muted-foreground">{description}</div>
      </div>
      {children}
    </div>
  );
}

export function ToggleRow({ label, checked, onChange }: { label: string; checked: boolean; onChange: (v: boolean) => void }) {
  return (
    <div className="flex items-center justify-between">
      <div className="text-[13px] text-muted-foreground">{label}</div>
      <Switch checked={checked} onCheckedChange={onChange} />
    </div>
  );
}
