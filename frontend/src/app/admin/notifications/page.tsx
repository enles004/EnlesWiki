"use client";

import { motion } from "framer-motion";

import { useEffect, useState, type ReactNode } from "react";
import { useCreateNotification, useAdminNotifications } from "@/hooks/use-admin-notifications";
import { useAdminUsers } from "@/hooks/use-users-management";
import { adminService, AdminUser } from "@/services/admin.service";
import { Skeleton } from "@/components/ui/skeleton";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";
import {
  Command,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
} from "@/components/ui/command";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from "@/components/ui/sheet";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Plus, Send, Bell, Check, ChevronsUpDown, Mail, Eye } from "lucide-react";
import { toast } from "sonner";
import { cn } from "@/libs/utils";
import {
  AdminPageFrame,
  AdminPageHeader,
  AdminTableShell,
  AdminEmptyState,
  PrimaryButton,
  GhostButton,
  StatusPill,
  fontMono,
} from "@/components/atomics/organisms/feature/admin/admin-kit";

const TH = "h-11 text-xs tracking-[0.14em] uppercase font-bold text-muted-foreground";
const fieldLabel =
  "text-[10px] tracking-[0.18em] uppercase font-bold text-muted-foreground/70";
const fieldBox =
  "rounded-xl border-border/40 bg-black/10 focus-visible:border-primary/50 focus-visible:ring-primary/20";

/* Full-width segmented control in the admin FilterPillGroup voice. */
function Segmented({
  options,
  value,
  onChange,
}: {
  options: { value: string; label: string }[];
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <div className="flex items-center gap-1 bg-black/10 border border-border/40 rounded-xl p-1">
      {options.map((opt) => (
        <button
          key={opt.value}
          type="button"
          onClick={() => onChange(opt.value)}
          className={cn(
            "flex-1 px-3 py-1.5 text-[11px] tracking-[0.1em] uppercase rounded-lg font-bold transition-all duration-300 cursor-pointer",
            value === opt.value
              ? "text-primary bg-primary/10 shadow-[0_0_8px_rgba(var(--primary),0.05)]"
              : "text-muted-foreground hover:text-foreground",
          )}
        >
          {opt.label}
        </button>
      ))}
    </div>
  );
}

/* Compact `// 01 · LABEL` section marker for use inside the dialog. */
function MiniMarker({
  number,
  label,
  right,
}: {
  number: string;
  label: string;
  right?: ReactNode;
}) {
  return (
    <div className="flex items-baseline justify-between pb-2.5 border-b border-border/40">
      <div className="flex items-baseline gap-2">
        <span className="text-[10px] tracking-[0.22em] text-primary font-semibold">
          {`// ${number}`}
        </span>
        <span className="text-[11px] tracking-[0.2em] uppercase font-semibold text-foreground">
          {label}
        </span>
      </div>
      {right}
    </div>
  );
}

function UserPicker({
  selected,
  onSelect,
}: {
  selected: AdminUser | null;
  onSelect: (user: AdminUser | null) => void;
}) {
  const [open, setOpen] = useState(false);
  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");

  useEffect(() => {
    const timer = setTimeout(() => setDebouncedSearch(search), 300);
    return () => clearTimeout(timer);
  }, [search]);

  const { users, isLoading } = useAdminUsers(1, 20, debouncedSearch);

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <Button
          variant="outline"
          role="combobox"
          aria-expanded={open}
          className="w-full justify-between rounded-xl border-border/40 bg-black/10 font-normal hover:bg-black/20"
        >
          {selected ? (
            <span className="flex items-center gap-2 truncate">
              <span className="truncate">{selected.username}</span>
              <span className="text-muted-foreground text-xs truncate">
                {selected.email}
              </span>
            </span>
          ) : (
            <span className="text-muted-foreground">Select user...</span>
          )}
          <ChevronsUpDown className="size-3.5 shrink-0 opacity-50" />
        </Button>
      </PopoverTrigger>
      <PopoverContent
        className="w-[var(--radix-popover-trigger-width)] p-0 rounded-xl border border-border/40 bg-card/95 backdrop-blur-md"
        align="start"
        style={{ fontFamily: fontMono }}
      >
        <Command shouldFilter={false}>
          <CommandInput
            placeholder="Search by username or email..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <CommandList>
            <CommandEmpty>
              {isLoading ? "Loading users..." : "No users found"}
            </CommandEmpty>
            <CommandGroup>
              {users.map((user: AdminUser) => (
                <CommandItem
                  key={user.id}
                  value={user.id}
                  onSelect={() => {
                    onSelect(user.id === selected?.id ? null : user);
                    setOpen(false);
                  }}
                  className="gap-2"
                >
                  <Check
                    className={cn(
                      "size-3.5 shrink-0",
                      selected?.id === user.id ? "opacity-100" : "opacity-0",
                    )}
                  />
                  <div className="flex flex-col min-w-0">
                    <span className="truncate text-sm">{user.username}</span>
                    <span className="truncate text-xs text-muted-foreground">
                      {user.email}
                    </span>
                  </div>
                </CommandItem>
              ))}
            </CommandGroup>
          </CommandList>
        </Command>
      </PopoverContent>
    </Popover>
  );
}

const EMAIL_TEMPLATES = [
  { value: "classic", label: "Classic", description: "Dark header, standard layout" },
  { value: "minimal", label: "Minimal", description: "Plain text-focused, no frame" },
  { value: "announcement", label: "Announcement", description: "Hero banner, centered" },
  { value: "alert", label: "Alert", description: "Amber accent for warnings" },
];

function EmailPreview({
  title,
  body,
  type,
  username,
  template,
  recipient,
}: {
  title: string;
  body: string;
  type: string;
  username?: string;
  template: string;
  recipient: string;
}) {
  const [preview, setPreview] = useState<{ subject: string; html: string } | null>(null);
  const [isRendering, setIsRendering] = useState(false);

  useEffect(() => {
    let cancelled = false;
    setIsRendering(true);
    const timer = setTimeout(async () => {
      try {
        const res = await adminService.previewNotificationEmail({
          title,
          body,
          type,
          username: username || "username",
          template,
        });
        if (!cancelled) setPreview(res.data.data);
      } catch {
        if (!cancelled) setPreview(null);
      } finally {
        if (!cancelled) setIsRendering(false);
      }
    }, 400);
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [title, body, type, username, template]);

  const templateLabel =
    EMAIL_TEMPLATES.find((tpl) => tpl.value === template)?.label ?? template;

  return (
    <div className="flex flex-col gap-4 min-h-0">
      <MiniMarker
        number="02"
        label="Email Preview"
        right={
          <span
            className={cn(
              "text-[10px] tracking-[0.16em] uppercase font-semibold transition-colors duration-300",
              isRendering ? "text-primary animate-pulse" : "text-muted-foreground/50",
            )}
          >
            {isRendering ? "Rendering…" : templateLabel}
          </span>
        }
      />

      {/* Mail-client window */}
      <div className="flex-1 min-h-0 flex flex-col rounded-xl border border-border/40 overflow-hidden shadow-lg shadow-black/20">
        {/* Window chrome */}
        <div className="flex items-center gap-2.5 px-3.5 py-2.5 border-b border-border/40 bg-muted/15">
          <div className="flex gap-1.5 shrink-0">
            <span className="size-2 rounded-full bg-destructive/40" />
            <span className="size-2 rounded-full bg-amber-400/40" />
            <span className="size-2 rounded-full bg-emerald-400/40" />
          </div>
          <span className="flex-1 text-center truncate text-[10px] tracking-[0.14em] uppercase text-muted-foreground/60 font-semibold">
            EnlesWiki Mailer
          </span>
          <Mail className="size-3 shrink-0 text-muted-foreground/40" />
        </div>

        {/* Envelope header */}
        <div
          className="px-4 py-2.5 bg-white border-b border-neutral-200"
          style={{ fontFamily: "system-ui, sans-serif" }}
        >
          <p className="m-0 text-[13px] font-semibold text-neutral-800 truncate">
            {preview?.subject ?? "—"}
          </p>
          <p className="m-0 mt-0.5 text-[11px] text-neutral-400 truncate">
            <span className="text-neutral-500">To:</span> {recipient}
            <span className="mx-1.5 text-neutral-300">·</span>
            <span className="text-neutral-500">From:</span> EnlesWiki
          </p>
        </div>

        {/* Rendered email */}
        <div className="flex-1 min-h-0 bg-white relative">
          {preview ? (
            <iframe
              title="Email preview"
              srcDoc={preview.html}
              sandbox=""
              className={cn(
                "w-full h-full min-h-[300px] border-0 transition-opacity duration-300",
                isRendering && "opacity-50",
              )}
            />
          ) : (
            <div className="flex items-center justify-center h-full min-h-[300px] text-xs text-neutral-400">
              {isRendering ? "Rendering preview…" : "Preview unavailable"}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default function NotificationsPage() {
  const [createOpen, setCreateOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [type, setType] = useState("admin");
  const [target, setTarget] = useState("all");
  const [template, setTemplate] = useState("classic");
  const [selectedUser, setSelectedUser] = useState<AdminUser | null>(null);

  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  
  const { data, isLoading } = useAdminNotifications({ page, page_size: pageSize });
  const logs = (data as any)?.data?.data || [];
  const total = (data as any)?.data?.metadata?.total || 0;
  const totalPages = Math.ceil(total / pageSize);

  const createMutation = useCreateNotification();

  const handleSubmit = () => {
    if (!title.trim()) {
      toast.error("Title is required");
      return;
    }
    if (target === "specific" && !selectedUser) {
      toast.error("Please select a user");
      return;
    }
    createMutation.mutate(
      {
        title: title.trim(),
        body: body.trim() || undefined,
        type,
        user_id: target === "specific" ? selectedUser?.id : undefined,
        template,
      },
      {
        onSuccess: () => {
          setCreateOpen(false);
          setTitle("");
          setBody("");
          setTarget("all");
          setTemplate("classic");
          setSelectedUser(null);
          setPage(1);
        },
      },
    );
  };

  return (
    <AdminPageFrame>
      <AdminPageHeader
        title="Notifications"
        eyebrow="Broadcast & system messages"
        count={total}
        icon={<Bell className="size-3" />}
        actions={
          <PrimaryButton onClick={() => setCreateOpen(true)}>
            <Plus className="size-3.5" />
            Create Notification
          </PrimaryButton>
        }
      />

      <AdminTableShell
        pagination={{
          currentPage: page,
          totalPages,
          pageSize,
          totalItems: total,
          onPageChange: setPage,
          onPageSizeChange: (s) => {
            setPageSize(s);
            setPage(1);
          },
        }}
      >
        <Table>
          <TableHeader className="bg-muted/15 border-b border-border/30 sticky top-0 z-10 backdrop-blur-md">
            <TableRow className="hover:bg-transparent border-b border-border/30">
              {["Title", "Body", "Type", "Target", "Date", ""].map((h, i) => (
                <TableHead
                  key={h || i}
                  className={cn(TH, i === 0 && "pl-6", h === "" && "w-12")}
                  style={{ fontFamily: fontMono }}
                >
                  {h}
                </TableHead>
              ))}
            </TableRow>
          </TableHeader>
          <TableBody>
            {isLoading ? (
              [...Array(6)].map((_, i) => (
                <TableRow key={i} className="border-b border-border/20">
                  <TableCell className="pl-6 py-4"><Skeleton className="h-4 w-40 rounded-md" /></TableCell>
                  <TableCell><Skeleton className="h-4 w-60 rounded-md" /></TableCell>
                  <TableCell><Skeleton className="h-5 w-16 rounded-full" /></TableCell>
                  <TableCell><Skeleton className="h-4 w-20 rounded-md" /></TableCell>
                  <TableCell><Skeleton className="h-4 w-28 rounded-md" /></TableCell>
                  <TableCell><Skeleton className="h-8 w-8 rounded-md" /></TableCell>
                </TableRow>
              ))
            ) : logs.length === 0 ? (
              <TableRow>
                <TableCell colSpan={6} className="h-72 text-center">
                  <AdminEmptyState message="Notification history will appear here" />
                </TableCell>
              </TableRow>
            ) : (
              logs.map((log: any, i: number) => (
                <motion.tr
                  key={log.id}
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ duration: 0.25, delay: i * 0.02 }}
                  className="group border-b border-border/20 transition-colors hover:bg-muted/10"
                >
                  <TableCell
                    className="pl-6 py-3.5 text-sm font-semibold text-foreground max-w-[200px] truncate"
                    style={{ fontFamily: fontMono }}
                  >
                    {log.title}
                  </TableCell>
                  <TableCell
                    className="max-w-[300px] truncate text-xs text-muted-foreground/80"
                    style={{ fontFamily: fontMono }}
                  >
                    {log.body || "—"}
                  </TableCell>
                  <TableCell>
                    <StatusPill tone={log.type === "admin" ? "sky" : "muted"}>{log.type}</StatusPill>
                  </TableCell>
                  <TableCell
                    className="text-xs text-muted-foreground tracking-wider"
                    style={{ fontFamily: fontMono }}
                  >
                    {log.user_id ? (
                      <span className="text-sky-400">{log.user_id.slice(0, 8)}…</span>
                    ) : (
                      <span className="uppercase opacity-60">Broadcast</span>
                    )}
                  </TableCell>
                  <TableCell
                    className="text-xs text-muted-foreground tabular-nums"
                    style={{ fontFamily: fontMono }}
                  >
                    {log.created_at ? new Date(log.created_at).toLocaleString() : "—"}
                  </TableCell>
                  <TableCell>
                    <Sheet>
                      <SheetTrigger asChild>
                        <button className="inline-flex h-8 w-8 items-center justify-center rounded-xl text-muted-foreground opacity-60 hover:opacity-100 hover:bg-primary/10 hover:text-primary transition-all duration-200 cursor-pointer">
                          <Eye className="size-4" />
                        </button>
                      </SheetTrigger>
                      <SheetContent className="sm:max-w-xl w-full border-l border-border/30 bg-background/95 backdrop-blur-xl flex flex-col p-0">
                        <SheetHeader className="p-6 border-b border-border/30">
                          <SheetTitle className="text-xl font-bold tracking-tight">Notification Details</SheetTitle>
                        </SheetHeader>
                        <ScrollArea className="flex-1 p-6">
                          <div className="space-y-6">
                            <div>
                              <h3 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider mb-2">Title</h3>
                              <div className="bg-muted/30 p-4 rounded-xl border border-border/40 text-sm font-semibold">{log.title}</div>
                            </div>
                            <div>
                              <h3 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider mb-2">Body</h3>
                              <div className="bg-muted/30 p-4 rounded-xl border border-border/40 text-sm whitespace-pre-wrap">{log.body || "No body content."}</div>
                            </div>
                            <div className="grid grid-cols-2 gap-4">
                              <div className="bg-muted/20 p-4 rounded-xl border border-border/40">
                                <h3 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider mb-3">Type</h3>
                                <StatusPill tone={log.type === "admin" ? "sky" : "muted"}>{log.type}</StatusPill>
                              </div>
                              <div className="bg-muted/20 p-4 rounded-xl border border-border/40">
                                <h3 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider mb-3">Target</h3>
                                <div className="text-sm">
                                  {log.user_id ? (
                                    <span className="text-sky-400 font-mono text-xs">{log.user_id}</span>
                                  ) : (
                                    <span className="opacity-60 uppercase tracking-widest text-[10px]">Broadcast</span>
                                  )}
                                </div>
                              </div>
                            </div>
                            <div>
                              <h3 className="text-sm font-semibold text-muted-foreground uppercase tracking-wider mb-2">ID & Date</h3>
                              <div className="bg-muted/20 p-4 rounded-xl border border-border/40 flex flex-col gap-2">
                                <div className="text-xs font-mono text-muted-foreground">ID: {log.id}</div>
                                <div className="text-sm font-mono">{log.created_at ? new Date(log.created_at).toLocaleString() : "—"}</div>
                              </div>
                            </div>
                          </div>
                        </ScrollArea>
                      </SheetContent>
                    </Sheet>
                  </TableCell>
                </motion.tr>
              ))
            )}
          </TableBody>
        </Table>
      </AdminTableShell>

      <Dialog open={createOpen} onOpenChange={setCreateOpen}>
        <DialogContent
          className="backdrop-blur-md bg-card/95 border border-border/40 rounded-2xl p-0 gap-0 sm:max-w-4xl max-h-[88vh] flex flex-col overflow-hidden"
          style={{ fontFamily: fontMono }}
        >
          {/* ── Header ── */}
          <DialogHeader className="px-7 pt-6 pb-5 border-b border-border/40 shrink-0">
            <div className="flex items-center gap-3.5">
              <div className="p-2.5 rounded-xl border border-primary/20 bg-primary/10 text-primary shrink-0">
                <Send className="size-4" />
              </div>
              <div className="space-y-1">
                <DialogTitle
                  className="text-lg font-bold tracking-tight"
                  style={{ fontStretch: "80%" }}
                >
                  Create Notification
                </DialogTitle>
                <DialogDescription className="text-[11px] text-muted-foreground tracking-[0.06em]">
                  In-app notification + templated email, delivered together.
                </DialogDescription>
              </div>
            </div>
          </DialogHeader>

          {/* ── Compose / Preview split ── */}
          <div className="grid md:grid-cols-2 gap-7 px-7 py-6 flex-1 min-h-0 overflow-y-auto">
            <div className="space-y-5">
              <MiniMarker number="01" label="Compose" />

              <div className="space-y-2">
                <label className={fieldLabel}>Title</label>
                <Input
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="Notification title"
                  maxLength={255}
                  className={fieldBox}
                />
              </div>

              <div className="space-y-2">
                <div className="flex items-baseline justify-between">
                  <label className={fieldLabel}>Body</label>
                  <span
                    className={cn(
                      "text-[10px] tabular-nums tracking-wide",
                      body.length > 960
                        ? "text-amber-400"
                        : "text-muted-foreground/40",
                    )}
                  >
                    {body.length}/1024
                  </span>
                </div>
                <Textarea
                  value={body}
                  onChange={(e) => setBody(e.target.value)}
                  placeholder="Notification body"
                  maxLength={1024}
                  className={cn(fieldBox, "min-h-24 max-h-44 resize-y")}
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <label className={fieldLabel}>Type</label>
                  <Segmented
                    options={[
                      { value: "admin", label: "Admin" },
                      { value: "system", label: "System" },
                    ]}
                    value={type}
                    onChange={setType}
                  />
                </div>
                <div className="space-y-2">
                  <label className={fieldLabel}>Target</label>
                  <Segmented
                    options={[
                      { value: "all", label: "All Users" },
                      { value: "specific", label: "One User" },
                    ]}
                    value={target}
                    onChange={setTarget}
                  />
                </div>
              </div>

              {target === "specific" && (
                <div className="space-y-2">
                  <label className={fieldLabel}>User</label>
                  <UserPicker selected={selectedUser} onSelect={setSelectedUser} />
                </div>
              )}

              <div className="space-y-2">
                <label className={fieldLabel}>Email Template</label>
                <div className="grid grid-cols-2 gap-2">
                  {EMAIL_TEMPLATES.map((tpl) => (
                    <button
                      key={tpl.value}
                      type="button"
                      onClick={() => setTemplate(tpl.value)}
                      className={cn(
                        "relative rounded-xl border p-3 pr-8 text-left transition-all duration-300 cursor-pointer",
                        template === tpl.value
                          ? "border-primary/50 bg-primary/[0.07] shadow-[0_0_12px_rgba(var(--primary),0.06)]"
                          : "border-border/40 bg-black/10 hover:border-border/80 hover:bg-black/20",
                      )}
                    >
                      <span
                        className={cn(
                          "absolute top-2.5 right-2.5 size-3.5 rounded-full border flex items-center justify-center transition-all duration-300",
                          template === tpl.value
                            ? "border-primary bg-primary text-primary-foreground"
                            : "border-border/60",
                        )}
                      >
                        {template === tpl.value && <Check className="size-2.5" />}
                      </span>
                      <span
                        className={cn(
                          "block text-[11px] tracking-[0.08em] uppercase font-bold transition-colors duration-300",
                          template === tpl.value
                            ? "text-primary"
                            : "text-foreground/80",
                        )}
                      >
                        {tpl.label}
                      </span>
                      <span className="block mt-1 text-[10px] leading-relaxed text-muted-foreground/70">
                        {tpl.description}
                      </span>
                    </button>
                  ))}
                </div>
              </div>
            </div>

            <EmailPreview
              title={title}
              body={body}
              type={type}
              username={target === "specific" ? selectedUser?.username : undefined}
              template={template}
              recipient={
                target === "specific"
                  ? selectedUser?.email ?? "selected user"
                  : "all active users"
              }
            />
          </div>

          {/* ── Footer ── */}
          <div className="flex items-center justify-between gap-4 px-7 py-4 border-t border-border/40 bg-muted/10 shrink-0">
            <p className="flex items-center gap-1.5 min-w-0 text-[10px] tracking-[0.08em] text-muted-foreground/60">
              <Mail className="size-3 shrink-0" />
              <span className="truncate">
                In-app + email ·{" "}
                {target === "specific"
                  ? selectedUser?.email ?? "select a user"
                  : "all active users"}
              </span>
            </p>
            <div className="flex items-center gap-2.5 shrink-0">
              <GhostButton onClick={() => setCreateOpen(false)}>Cancel</GhostButton>
              <PrimaryButton onClick={handleSubmit} disabled={createMutation.isPending}>
                <Send className="size-3.5" />
                {createMutation.isPending ? "Sending…" : "Send"}
              </PrimaryButton>
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </AdminPageFrame>
  );
}
