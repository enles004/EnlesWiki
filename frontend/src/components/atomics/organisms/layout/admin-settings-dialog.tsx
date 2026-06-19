"use client";

import { useState, useEffect } from "react";
import { useAdminSettings, useUpdateSetting } from "@/hooks/use-admin-settings";
import {
  Dialog,
  DialogContent,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import {
  Settings2,
  Key,
  Cpu,
  Eye,
  EyeOff,
  Loader2,
} from "lucide-react";
import { cn } from "@/libs/utils";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { toast } from "sonner";

type AdminSection = "general" | "system";

const SECTIONS: {
  section: AdminSection;
  label: string;
  icon: React.ElementType;
}[] = [
  { section: "general", label: "General", icon: Settings2 },
  { section: "system", label: "System", icon: Cpu },
];

function SettingField({
  label,
  value,
  type = "text",
  onSave,
  isPassword = false,
}: {
  label: string;
  value: string;
  type?: string;
  onSave: (value: string) => void;
  isPassword?: boolean;
}) {
  const [showPassword, setShowPassword] = useState(false);
  const [localValue, setLocalValue] = useState(value);
  const [isDirty, setIsDirty] = useState(false);

  useEffect(() => {
    setLocalValue(value);
  }, [value]);

  const handleSave = () => {
    onSave(localValue);
    setIsDirty(false);
  };

  return (
    <div className="space-y-1.5">
      <label className="text-xs font-medium text-foreground/70">{label}</label>
      <div className="flex gap-2 items-start">
        <div className="relative flex-1">
          {type === "textarea" ? (
            <Textarea
              value={localValue}
              onChange={(e) => { setLocalValue(e.target.value); setIsDirty(true); }}
              rows={4}
              className="resize-none text-xs font-mono"
            />
          ) : (
            <Input
              type={isPassword && !showPassword ? "password" : "text"}
              value={localValue}
              onChange={(e) => { setLocalValue(e.target.value); setIsDirty(true); }}
              className={isPassword ? "pr-10" : ""}
            />
          )}
          {isPassword && (
            <button
              type="button"
              onClick={() => setShowPassword(!showPassword)}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
            >
              {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
            </button>
          )}
        </div>
        {isDirty && (
          <Button size="sm" onClick={handleSave} className="mt-1">Save</Button>
        )}
      </div>
    </div>
  );
}

function GeneralSettings({ settings, onSave }: { settings: Record<string, string>; onSave: (key: string, value: string) => void }) {
  return (
    <div className="space-y-4">
      <SettingField label="Application Name" value={settings["site.name"] || ""} onSave={(v) => onSave("site.name", v)} />
      <SettingField label="Site Description" value={settings["site.description"] || ""} onSave={(v) => onSave("site.description", v)} />
      <SettingField label="Site URL" value={settings["site.url"] || ""} onSave={(v) => onSave("site.url", v)} />
    </div>
  );
}



function SystemSettings({ settings, onSave }: { settings: Record<string, string>; onSave: (key: string, value: string) => void }) {
  const systemKeys = Object.keys(settings).filter(
    (k) => !k.startsWith("site.") && !k.startsWith("llm.")
  );

  if (systemKeys.length === 0) {
    return (
      <div className="text-sm text-muted-foreground py-4 text-center">
        No additional system settings configured
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {systemKeys.map((key) => (
        <SettingField key={key} label={key} value={settings[key] || ""} onSave={(v) => onSave(key, v)} />
      ))}
    </div>
  );
}

interface AdminSettingsDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function AdminSettingsDialog({ open, onOpenChange }: AdminSettingsDialogProps) {
  const [activeSection, setActiveSection] = useState<AdminSection>("general");
  const { data, isLoading } = useAdminSettings();
  const updateSetting = useUpdateSetting();

  const settingsArray = (data as any)?.data?.data || [];
  const settingsMap: Record<string, string> = {};
  if (Array.isArray(settingsArray)) {
    settingsArray.forEach((s: any) => {
      settingsMap[s.key] = s.value;
    });
  }

  const handleSave = (key: string, value: string) => {
    updateSetting.mutate({ key, value });
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="!flex !flex-col overflow-hidden p-0 rounded-2xl border border-border/60 shadow-2xl h-[min(560px,80vh)] md:max-w-[700px]">
        <DialogTitle className="sr-only">Admin Settings</DialogTitle>
        <DialogDescription className="sr-only">
          Configure system settings.
        </DialogDescription>
        <div className="flex h-full">
          <nav className="hidden md:flex w-[180px] shrink-0 flex-col border-r border-border/40 bg-muted/10">
            <div className="flex items-center gap-2 px-4 pt-5 pb-3">
              <div className="bg-gradient-to-br from-amber-500 to-orange-600 text-white flex size-7 items-center justify-center rounded-lg">
                <Settings2 className="size-3.5" />
              </div>
              <span className="text-sm font-semibold tracking-tight">Admin</span>
            </div>
            <div className="flex-1 min-h-0 overflow-y-auto px-2">
              <div className="flex flex-col gap-0.5 py-1">
                {SECTIONS.map((item) => {
                  const Icon = item.icon;
                  const isActive = activeSection === item.section;
                  return (
                    <button
                      key={item.section}
                      onClick={() => setActiveSection(item.section)}
                      className={cn(
                        "flex items-center gap-2.5 px-3 py-2 rounded-lg text-[13px] transition-colors cursor-pointer w-full text-left",
                        isActive
                          ? "bg-accent text-foreground font-medium"
                          : "text-muted-foreground hover:text-foreground hover:bg-accent/50"
                      )}
                    >
                      <Icon className="size-4 shrink-0" />
                      {item.label}
                    </button>
                  );
                })}
              </div>
            </div>
          </nav>
          <main className="flex-1 min-w-0 flex flex-col overflow-hidden">
            <header className="flex h-12 shrink-0 items-center px-6 border-b border-border/30">
              <span className="text-[13px] font-medium text-muted-foreground">
                {SECTIONS.find((s) => s.section === activeSection)?.label}
              </span>
            </header>
            <div className="flex-1 overflow-y-auto scroll-smooth p-6">
              {isLoading ? (
                <div className="flex items-center justify-center py-8">
                  <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
                </div>
              ) : (
                <>
                  {activeSection === "general" && <GeneralSettings settings={settingsMap} onSave={handleSave} />}
                  {activeSection === "system" && <SystemSettings settings={settingsMap} onSave={handleSave} />}
                </>
              )}
            </div>
          </main>
        </div>
      </DialogContent>
    </Dialog>
  );
}
