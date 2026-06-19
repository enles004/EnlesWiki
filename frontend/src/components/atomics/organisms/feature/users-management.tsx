"use client";

import { useState, useEffect, useRef, useMemo } from "react";
import { useAdminUsers, useToggleUserStatus, useDeleteUser } from "@/hooks/use-users-management";
import { useDebounce } from "@/hooks/use-debounce";
import {
  MoreHorizontal,
  Search,
  Plus,
  Ban,
  Unlock,
  Trash2,
  Eye,
  Github,
  Users,
} from "lucide-react";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuTrigger,
  DropdownMenuSeparator,
  DropdownMenuItem,
} from "@/components/ui/dropdown-menu";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/libs/utils";
import { AdminUser } from "@/services/admin.service";
import { TablePagination } from "@/components/ui/table-pagination";
import { AddUserDialog } from "../dialogs/add-user-dialog";
import { ViewUserDetailDialog } from "../dialogs/view-user-detail-dialog";
import { UserActionConfirmDialog } from "../dialogs/user-action-confirm-dialog";
import { useMe } from "@/hooks/use-me";
import { motion, useMotionValue, useInView, animate as motionAnimate } from "framer-motion";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  useReactTable,
  getCoreRowModel,
  flexRender,
  type ColumnDef,
} from "@tanstack/react-table";

/* ── Theme tokens ────────────────────────────────────────────────────── */
const fontDisplay = `"Recursive", system-ui, sans-serif`;
const fontMono    = `"Recursive", ui-monospace, monospace`;

/* ── Count-up ────────────────────────────────────────────────────────── */
function CountUp({ to, duration = 1.0 }: { to: number; duration?: number }) {
  const ref      = useRef<HTMLSpanElement>(null);
  const isInView = useInView(ref, { once: true });
  const mv       = useMotionValue(0);
  const [val, setVal] = useState(0);

  useEffect(() => {
    if (!isInView) return;
    const controls = motionAnimate(mv, to, {
      duration,
      ease: [0.16, 1, 0.3, 1],
      onUpdate: (v) => setVal(v),
    });
    return controls.stop;
  }, [isInView, to, duration, mv]);

  return (
    <span ref={ref} className="tabular-nums font-bold">
      {Math.round(val).toLocaleString("en-US")}
    </span>
  );
}

/* ── User actions dropdown ──────────────────────────────────────────── */
function UserActions({
  user,
  isCurrentUser,
  onView,
  onBlock,
  onRemove,
}: {
  user: AdminUser;
  isCurrentUser: boolean;
  onView: (user: AdminUser) => void;
  onBlock: (user: AdminUser) => void;
  onRemove: (user: AdminUser) => void;
}) {
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          variant="ghost"
          size="icon"
          className="h-8 w-8 opacity-60 hover:opacity-100 data-[state=open]:opacity-100 hover:bg-muted/30 transition-all duration-200 rounded-xl cursor-pointer"
        >
          <MoreHorizontal className="h-4 w-4" />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-44 rounded-xl border border-border/40 backdrop-blur-md bg-card/90 shadow-xl font-mono text-xs">
        <DropdownMenuItem className="cursor-pointer rounded-lg" onClick={() => onView(user)}>
          <Eye className="mr-2 h-3.5 w-3.5 text-muted-foreground" />
          View detail
        </DropdownMenuItem>
        <DropdownMenuItem
          disabled={isCurrentUser}
          className={cn(
            "cursor-pointer rounded-lg", 
            isCurrentUser && "opacity-40 cursor-not-allowed"
          )}
          onClick={() => !isCurrentUser && onBlock(user)}
        >
          {user.active ? (
            <>
              <Ban className="mr-2 h-3.5 w-3.5 text-amber-500" />
              Block user
            </>
          ) : (
            <>
              <Unlock className="mr-2 h-3.5 w-3.5 text-emerald-400" />
              Unblock user
            </>
          )}
        </DropdownMenuItem>
        <DropdownMenuSeparator className="border-border/20" />
        <DropdownMenuItem
          disabled={isCurrentUser}
          className={cn(
            "cursor-pointer text-destructive dark:text-red-400 focus:text-red-500 focus:bg-destructive/10 rounded-lg",
            isCurrentUser && "opacity-40 cursor-not-allowed"
          )}
          onClick={() => !isCurrentUser && onRemove(user)}
        >
          <Trash2 className="mr-2 h-3.5 w-3.5" />
          Remove user
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}

/* ── Filter pill button ──────────────────────────────────────────────── */
function FilterPill({
  label,
  active,
  onClick,
}: {
  label: string;
  active: boolean;
  onClick: () => void;
}) {
  return (
    <button
      onClick={onClick}
      className={cn(
        "px-3.5 py-1.5 text-xs tracking-[0.12em] uppercase rounded-lg transition-all duration-300 font-mono font-semibold cursor-pointer",
        active 
          ? "text-primary bg-primary/10 border-transparent shadow-[0_0_8px_rgba(var(--primary),0.05)]" 
          : "text-muted-foreground hover:text-foreground bg-transparent border-transparent"
      )}
    >
      {label}
    </button>
  );
}

/* ── Main component ─────────────────────────────────────────────────── */
interface UsersManagementProps extends React.ComponentProps<"div"> {}

export function UsersManagement({ className, ...props }: UsersManagementProps) {
  const { data: currentUser } = useMe();
  const [page, setPage]           = useState(1);
  const [page_size, setPageSize]  = useState(10);
  const [search, setSearch]       = useState("");
  const [filterAccount, setFilterAccount] = useState<string>("all");
  const [filterGithub, setFilterGithub]   = useState<string>("all");

  const [rowSelection, setRowSelection] = useState<Record<string, boolean>>({});

  const debouncedSearch = useDebounce(search, 500);

  // Clear selection state and reset to page 1 on search/filter changes
  useEffect(() => {
    setPage(1);
    setRowSelection({});
  }, [debouncedSearch, filterAccount, filterGithub]);

  const status_account        = filterAccount === "all" ? undefined : filterAccount === "active";
  const status_github_linked  = filterGithub  === "all" ? undefined : filterGithub  === "linked";

  const { users, totalPages, totalItems, isLoading } = useAdminUsers(
    page,
    page_size,
    debouncedSearch,
    status_account,
    status_github_linked,
  );

  const toggleStatusMutation = useToggleUserStatus();
  const deleteUserMutation   = useDeleteUser();

  const [selectedUser, setSelectedUser]     = useState<AdminUser | null>(null);
  const [viewDialogOpen, setViewDialogOpen] = useState(false);
  const [blockDialogOpen, setBlockDialogOpen] = useState(false);
  const [removeDialogOpen, setRemoveDialogOpen] = useState(false);

  const openViewDialog   = (u: AdminUser) => { setSelectedUser(u); setViewDialogOpen(true); };
  const openBlockDialog  = (u: AdminUser) => { setSelectedUser(u); setBlockDialogOpen(true); };
  const openRemoveDialog = (u: AdminUser) => { setSelectedUser(u); setRemoveDialogOpen(true); };

  const onConfirmBlock = () => {
    if (selectedUser) {
      toggleStatusMutation.mutate(
        { id: selectedUser.id, active: !selectedUser.active },
        { onSuccess: () => setBlockDialogOpen(false) }
      );
    }
  };

  const onConfirmRemove = () => {
    if (selectedUser) {
      deleteUserMutation.mutate(selectedUser.id, {
        onSuccess: () => setRemoveDialogOpen(false),
      });
    }
  };

  // Generate profile avatars using character code hash
  const getAvatarGradient = (username: string) => {
    const gradients = [
      "from-indigo-500 to-purple-500 text-indigo-50 shadow-indigo-500/10",
      "from-emerald-400 to-teal-600 text-emerald-50 shadow-teal-500/10",
      "from-pink-500 to-rose-500 text-pink-50 shadow-rose-500/10",
      "from-amber-400 to-orange-500 text-amber-50 shadow-orange-500/10",
      "from-blue-500 to-sky-500 text-blue-50 shadow-blue-500/10",
      "from-violet-500 to-fuchsia-600 text-violet-50 shadow-violet-500/10",
    ];
    let sum = 0;
    for (let i = 0; i < username.length; i++) {
      sum += username.charCodeAt(i);
    }
    return gradients[sum % gradients.length];
  };

  // Define Columns for TanStack Table
  const columns = useMemo<ColumnDef<AdminUser>[]>(
    () => [
      {
        id: "select",
        header: ({ table }) => (
          <div className="flex items-center justify-center">
            <Checkbox
              checked={
                table.getIsAllPageRowsSelected() ||
                (table.getIsSomePageRowsSelected() && "indeterminate")
              }
              onCheckedChange={(value) => table.toggleAllPageRowsSelected(!!value)}
              aria-label="Select all"
            />
          </div>
        ),
        cell: ({ row }) => (
          <div className="flex items-center justify-center">
            <Checkbox
              checked={row.getIsSelected()}
              onCheckedChange={(value) => row.toggleSelected(!!value)}
              aria-label="Select row"
            />
          </div>
        ),
        enableSorting: false,
        enableHiding: false,
      },
      {
        accessorKey: "username",
        header: () => <span className="pl-2">User</span>,
        cell: ({ row }) => {
          const user = row.original;
          const isCurrentUser = currentUser?.id === user.id;
          const avatarGrad = getAvatarGradient(user.username);
          return (
            <div className="flex items-center gap-3.5 pl-2">
              <div className="min-w-0">
                <button 
                  onClick={() => openViewDialog(user)}
                  className="text-sm font-semibold text-foreground hover:text-primary transition-colors text-left leading-snug flex items-center gap-2 cursor-pointer bg-transparent border-none outline-none p-0"
                >
                  {user.username}
                  {isCurrentUser && (
                    <span className="text-[10px] font-mono tracking-[0.2em] uppercase text-muted-foreground/60 px-1 bg-muted/40 rounded border border-border/20 font-bold">
                      you
                    </span>
                  )}
                </button>
                <div className="text-xs text-muted-foreground font-mono truncate max-w-[200px]">
                  {user.email}
                </div>
              </div>
            </div>
          );
        },
        enableHiding: false,
      },
      {
        accessorKey: "role",
        header: "Role",
        cell: ({ row }) => {
          const user = row.original;
          const isAdmin = user.role === "admin";
          return (
            <span className={cn(
              "inline-flex items-center px-2.5 py-1 rounded-full text-xs tracking-widest font-bold uppercase border font-mono",
              isAdmin 
                ? "bg-violet-500/10 border-violet-500/20 text-violet-400 shadow-[0_0_8px_rgba(139,92,246,0.1)]" 
                : "bg-muted/30 border-border/30 text-muted-foreground"
            )}>
              {user.role}
            </span>
          );
        }
      },
      {
        accessorKey: "is_github_linked",
        header: "GitHub Connection",
        cell: ({ row }) => {
          const user = row.original;
          return (
            <span className={cn(
              "inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs tracking-wider uppercase border font-mono font-semibold",
              user.is_github_linked
                ? "bg-emerald-500/10 border-emerald-500/20 text-emerald-400 shadow-[0_0_8px_rgba(16,185,129,0.1)]"
                : "bg-muted/20 border-border/20 text-muted-foreground/60"
            )}>
              <Github className="size-3 shrink-0" />
              {user.is_github_linked ? "Linked" : "None"}
            </span>
          );
        }
      },
      {
        accessorKey: "repo_count",
        header: () => <span className="block text-center w-full">Repositories</span>,
        cell: ({ row }) => {
          const user = row.original;
          return (
            <div className="text-center">
              <span className="font-mono text-xs font-semibold text-foreground bg-muted/20 px-2.5 py-0.5 rounded-md border border-border/20">
                {user.repo_count}
              </span>
            </div>
          );
        }
      },
      {
        accessorKey: "active",
        header: "Status",
        cell: ({ row }) => {
          const user = row.original;
          return (
            <span className={cn(
              "inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs tracking-wider uppercase border font-mono font-semibold",
              user.active
                ? "bg-emerald-500/10 border-emerald-500/20 text-emerald-400 shadow-[0_0_8px_rgba(16,185,129,0.1)]"
                : "bg-destructive/10 border-destructive/25 text-destructive shadow-[0_0_8px_rgba(239,68,68,0.1)]"
            )}>
              <span className={cn(
                "size-1.5 rounded-full shrink-0 relative",
                user.active ? "bg-emerald-400" : "bg-destructive"
              )}>
                <span className={cn(
                  "animate-ping absolute inline-flex h-full w-full rounded-full opacity-60",
                  user.active ? "bg-emerald-400" : "bg-destructive"
                )} />
              </span>
              {user.active ? "Active" : "Blocked"}
            </span>
          );
        }
      },
      {
        id: "actions",
        cell: ({ row }) => {
          const user = row.original;
          const isCurrentUser = currentUser?.id === user.id;
          return (
            <div className="flex justify-end">
              <UserActions
                user={user}
                isCurrentUser={isCurrentUser}
                onView={openViewDialog}
                onBlock={openBlockDialog}
                onRemove={openRemoveDialog}
              />
            </div>
          );
        },
        enableSorting: false,
        enableHiding: false,
      }
    ],
    [currentUser]
  );

  const table = useReactTable({
    data: users,
    columns,
    state: {
      rowSelection,
    },
    getRowId: (row) => row.id,
    enableRowSelection: true,
    onRowSelectionChange: setRowSelection,
    getCoreRowModel: getCoreRowModel(),
  });

  const selectedCount = Object.keys(rowSelection).filter(id => rowSelection[id]).length;

  return (
    <div
      className={cn("flex flex-col w-full h-full relative", className)}
      style={{ fontFamily: `"Recursive", system-ui, sans-serif` }}
      {...props}
    >
      {/* Decorative backdrop ambient lighting */}
      <div className="absolute top-[5%] right-[10%] size-[350px] rounded-full bg-primary/5 blur-[100px] pointer-events-none" />
      <div className="absolute bottom-[10%] left-[-5%] size-[400px] rounded-full bg-blue-500/3 blur-[120px] pointer-events-none" />

      {/* ── Page header ── */}
      <div className="flex items-end justify-between px-8 pt-8 pb-6 border-b border-border/40 shrink-0 relative z-10">
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
        >
          <div
            className="text-[clamp(2.2rem,4vw,3rem)] leading-none font-bold tracking-[-0.03em] mb-1.5"
            style={{ fontFamily: fontDisplay, fontStretch: "80%", color: "var(--foreground)" }}
          >
            {isLoading ? (
              <span className="opacity-20 animate-pulse">—</span>
            ) : (
              <CountUp to={totalItems} />
            )}
          </div>
          <div
            className="text-xs tracking-[0.16em] uppercase text-muted-foreground/80 font-bold flex items-center gap-1.5"
            style={{ fontFamily: fontMono }}
          >
            <Users className="size-3 text-primary" />
            Users registered
          </div>
        </motion.div>

        <AddUserDialog>
          <button
            className="flex items-center gap-2 px-5 py-2.5 text-xs font-mono tracking-[0.12em] uppercase transition-all duration-300 hover:opacity-90 active:scale-[0.98] rounded-xl font-bold bg-primary text-primary-foreground hover:shadow-lg hover:shadow-primary/20 cursor-pointer relative z-10"
            style={{ fontFamily: fontMono }}
          >
            <Plus className="size-3.5" />
            Add User
          </button>
        </AddUserDialog>
      </div>

      {/* ── Filter + search bar ── */}
      <div className="flex flex-col md:flex-row items-stretch md:items-center justify-between gap-4 px-8 py-4 border-b border-border/40 bg-card/10 backdrop-blur-xs shrink-0 relative z-10">
        {/* Search */}
        <div className="relative flex-1 max-w-sm flex items-center gap-3 px-3.5 py-2 rounded-xl border border-border/40 bg-black/10 focus-within:border-primary/50 focus-within:bg-black/25 focus-within:shadow-[0_0_10px_rgba(var(--primary),0.08)] transition-all duration-300">
          <Search className="size-3.5 shrink-0 text-muted-foreground/80" />
          <input
            type="search"
            placeholder="Search credentials or usernames..."
            className="flex-1 bg-transparent text-sm tracking-[0.04em] outline-none text-foreground placeholder:text-muted-foreground/50 font-mono"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>

        {/* Filters Panel */}
        <div className="flex items-center gap-2.5 flex-wrap">
          {/* Account status filters */}
          <div className="flex items-center gap-1.5 bg-muted/20 border border-border/40 rounded-xl p-1 backdrop-blur-sm">
            {[
              { value: "all",      label: "All" },
              { value: "active",   label: "Active" },
              { value: "inactive", label: "Blocked" },
            ].map((opt) => (
              <FilterPill
                key={opt.value}
                label={opt.label}
                active={filterAccount === opt.value}
                onClick={() => setFilterAccount(opt.value)}
              />
            ))}
          </div>

          {/* GitHub association filters */}
          <div className="flex items-center gap-1.5 bg-muted/20 border border-border/40 rounded-xl p-1 backdrop-blur-sm">
            {[
              { value: "all",      label: "All" },
              { value: "linked",   label: "GitHub ✓" },
              { value: "unlinked", label: "No GitHub" },
            ].map((opt) => (
              <FilterPill
                key={opt.value}
                label={opt.label}
                active={filterGithub === opt.value}
                onClick={() => setFilterGithub(opt.value)}
              />
            ))}
          </div>
        </div>
      </div>

      {/* ── DataTable Roster Container ── */}
      <div className="flex-1 min-h-0 flex flex-col overflow-hidden px-8 py-5 relative z-10">
        <div className="flex-1 min-h-0 border border-border/40 bg-card/15 backdrop-blur-md rounded-2xl overflow-hidden flex flex-col shadow-lg shadow-black/10">
          
          {/* Desktop TanStack Table View */}
          <div className="hidden md:block flex-1 overflow-auto">
            <Table>
              <TableHeader className="bg-muted/15 border-b border-border/30 sticky top-0 z-10 backdrop-blur-md">
                {table.getHeaderGroups().map((headerGroup) => (
                  <TableRow key={headerGroup.id} className="hover:bg-transparent border-b border-border/30">
                    {headerGroup.headers.map((header) => {
                      return (
                        <TableHead 
                          key={header.id} 
                          className="h-11 text-xs tracking-[0.14em] uppercase font-bold text-muted-foreground font-mono"
                        >
                          {header.isPlaceholder
                            ? null
                            : flexRender(
                                header.column.columnDef.header,
                                header.getContext()
                              )}
                        </TableHead>
                      );
                    })}
                  </TableRow>
                ))}
              </TableHeader>
              <TableBody className="**:data-[slot=table-cell]:first:w-[45px] **:data-[slot=table-cell]:first:text-center **:data-[slot=table-cell]:first:pl-4">
                {isLoading ? (
                  [...Array(5)].map((_, i) => (
                    <TableRow key={i} className="border-b border-border/20">
                      <TableCell className="w-[45px] pl-4"><Skeleton className="size-4 rounded mx-auto" /></TableCell>
                      <TableCell className="pl-2 py-4">
                        <div className="flex items-center gap-3">
                          <Skeleton className="size-8.5 rounded-xl shrink-0" />
                          <div className="space-y-1.5">
                            <Skeleton className="h-3.5 w-28 rounded-md" />
                            <Skeleton className="h-3 w-40 rounded-md" />
                          </div>
                        </div>
                      </TableCell>
                      <TableCell><Skeleton className="h-5 w-12 rounded-full" /></TableCell>
                      <TableCell><Skeleton className="h-5 w-16 rounded-full" /></TableCell>
                      <TableCell className="text-center"><Skeleton className="h-5 w-6 rounded-md mx-auto" /></TableCell>
                      <TableCell><Skeleton className="h-5 w-14 rounded-full" /></TableCell>
                      <TableCell className="pr-6"><Skeleton className="h-7 w-7 rounded-lg" /></TableCell>
                    </TableRow>
                  ))
                ) : users.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={table.getVisibleLeafColumns().length} className="h-72 text-center">
                      <div className="flex flex-col items-center justify-center font-mono">
                        <div className="text-[4rem] font-bold tracking-[-0.04em] opacity-[0.06] mb-2 font-display">00</div>
                        <p className="text-xs tracking-[0.14em] uppercase text-muted-foreground/50 font-bold">No users match your criteria</p>
                      </div>
                    </TableCell>
                  </TableRow>
                ) : (
                  table.getRowModel().rows.map((row) => {
                    const isSelected = row.getIsSelected();
                    return (
                      <TableRow 
                        key={row.id} 
                        className={cn(
                          "group border-b border-border/20 transition-colors",
                          isSelected 
                            ? "bg-primary/5 hover:bg-primary/8" 
                            : "hover:bg-muted/10"
                        )}
                      >
                        {row.getVisibleCells().map((cell) => (
                          <TableCell key={cell.id} className="py-3.5">
                            {flexRender(cell.column.columnDef.cell, cell.getContext())}
                          </TableCell>
                        ))}
                      </TableRow>
                    );
                  })
                )}
              </TableBody>
            </Table>
          </div>

          {/* Mobile Card Deck View (leveraging TanStack state) */}
          <div className="md:hidden flex-1 overflow-auto">
            {isLoading ? (
              <div className="p-4 space-y-4">
                {[...Array(3)].map((_, i) => (
                  <div key={i} className="p-4 border border-border/20 rounded-2xl bg-card/10 space-y-3">
                    <Skeleton className="h-6 w-24 rounded-md" />
                    <Skeleton className="h-4 w-full rounded-md" />
                  </div>
                ))}
              </div>
            ) : users.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-20 font-mono">
                <div className="text-[4rem] font-bold opacity-[0.06] mb-2 font-display">00</div>
                <p className="text-xs tracking-[0.14em] uppercase text-muted-foreground/50 font-bold">No users match your criteria</p>
              </div>
            ) : (
              <div className="divide-y divide-border/20">
                {table.getRowModel().rows.map((row) => {
                  const user = row.original;
                  const isCurrentUser = currentUser?.id === user.id;
                  const avatarGrad = getAvatarGradient(user.username);
                  const isSelected = row.getIsSelected();
                  
                  return (
                    <div 
                      key={user.id} 
                      className={cn(
                        "p-5 space-y-4 transition-colors",
                        isSelected ? "bg-primary/5" : "hover:bg-muted/5"
                      )}
                    >
                      <div className="flex items-start justify-between gap-3">
                        <div className="flex items-center gap-3 min-w-0">
                          <Checkbox
                            checked={isSelected}
                            onCheckedChange={(value) => row.toggleSelected(!!value)}
                            aria-label="Select row"
                            className="mr-1"
                          />
                          <div className="min-w-0">
                            <button 
                              onClick={() => openViewDialog(user)}
                              className="text-sm font-semibold text-foreground truncate flex items-center gap-2 cursor-pointer bg-transparent border-none outline-none p-0 text-left"
                            >
                              {user.username}
                              {isCurrentUser && (
                                <span className="text-[10px] font-mono tracking-[0.2em] uppercase text-muted-foreground/60 px-1 bg-muted/40 rounded border border-border/20 font-bold">
                                  you
                                </span>
                              )}
                            </button>
                            <div className="text-xs truncate text-muted-foreground font-mono">
                              {user.email}
                            </div>
                          </div>
                        </div>
                        <UserActions
                          user={user}
                          isCurrentUser={isCurrentUser}
                          onView={openViewDialog}
                          onBlock={openBlockDialog}
                          onRemove={openRemoveDialog}
                        />
                      </div>

                      <div className="grid grid-cols-2 gap-3 pt-3.5 border-t border-border/30">
                        <div>
                          <div className="text-[10px] tracking-[0.16em] uppercase text-muted-foreground/60 font-mono mb-1 font-bold">
                            Role
                          </div>
                          <span className={cn(
                            "inline-flex items-center px-2.5 py-0.5 rounded-full text-xs tracking-widest font-bold uppercase border font-mono",
                            user.role === "admin"
                              ? "bg-violet-500/10 border-violet-500/20 text-violet-400"
                              : "bg-muted/30 border-border/30 text-muted-foreground"
                          )}>
                            {user.role}
                          </span>
                        </div>

                        <div>
                          <div className="text-[10px] tracking-[0.16em] uppercase text-muted-foreground/60 font-mono mb-1 font-bold">
                            Status
                          </div>
                          <span className={cn(
                            "inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs tracking-wider uppercase border font-mono font-bold",
                            user.active
                              ? "bg-emerald-500/10 border-emerald-500/20 text-emerald-400"
                              : "bg-destructive/10 border-destructive/25 text-destructive"
                          )}>
                            <span className={cn(
                              "size-1.5 rounded-full",
                              user.active ? "bg-emerald-400" : "bg-destructive"
                            )} />
                            {user.active ? "Active" : "Blocked"}
                          </span>
                        </div>

                        <div>
                          <div className="text-[10px] tracking-[0.16em] uppercase text-muted-foreground/60 font-mono mb-1 font-bold">
                            GitHub
                          </div>
                          <span className={cn(
                            "inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs tracking-wider uppercase border font-mono font-bold",
                            user.is_github_linked ? "bg-emerald-500/10 border-emerald-500/20 text-emerald-400" : "bg-muted/20 border-border/20 text-muted-foreground/60"
                          )}>
                            <Github className="size-2.5" />
                            {user.is_github_linked ? "Linked" : "None"}
                          </span>
                        </div>

                        <div>
                          <div className="text-[10px] tracking-[0.16em] uppercase text-muted-foreground/60 font-mono mb-1 font-bold">
                            Repos
                          </div>
                          <span className="font-mono text-xs font-semibold text-foreground bg-muted/20 px-2 py-0.5 rounded-md border border-border/20">
                            {user.repo_count}
                          </span>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          {/* Consolidated Pagination Footer */}
          <div className="px-6 py-4 border-t border-border/40 bg-muted/5 mt-auto">
            <TablePagination
              currentPage={page}
              totalPages={totalPages}
              pageSize={page_size}
              totalItems={totalItems}
              selectedCount={selectedCount}
              onPageChange={(p) => setPage(p)}
              onPageSizeChange={(s) => { setPageSize(s); setPage(1); }}
            />
          </div>

        </div>
      </div>

      {/* ── Dialogs ── */}
      <ViewUserDetailDialog
        user={selectedUser}
        open={viewDialogOpen}
        onOpenChange={setViewDialogOpen}
      />
      <UserActionConfirmDialog
        open={blockDialogOpen}
        onOpenChange={setBlockDialogOpen}
        title={selectedUser?.active ? "Block User" : "Unblock User"}
        description={
          selectedUser?.active
            ? `Are you sure you want to block ${selectedUser?.username}? They will no longer be able to access the system.`
            : `Are you sure you want to unblock ${selectedUser?.username}? They will regain access to the system.`
        }
        actionLabel={selectedUser?.active ? "Block" : "Unblock"}
        variant={selectedUser?.active ? "destructive" : "default"}
        onConfirm={onConfirmBlock}
        isLoading={toggleStatusMutation.isPending}
      />
      <UserActionConfirmDialog
        open={removeDialogOpen}
        onOpenChange={setRemoveDialogOpen}
        title="Remove User"
        description={
          <span>
            Are you sure you want to remove{" "}
            <span className="font-semibold" style={{ color: "var(--foreground)" }}>
              {selectedUser?.username}
            </span>
            ? This action cannot be undone.
          </span>
        }
        actionLabel="Remove"
        variant="destructive"
        onConfirm={onConfirmRemove}
        isLoading={deleteUserMutation.isPending}
      />
    </div>
  );
}
