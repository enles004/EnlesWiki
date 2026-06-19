"use client";

import { useState, useEffect, useRef, useCallback } from "react";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Check, Github, ExternalLink, Unplug, Lock, Calendar, ShieldCheck, RefreshCcw, Camera, Upload, X } from "lucide-react";
import { useMe, meKeys } from "@/hooks/use-me";
import { useTranslation } from "@/i18n/use-translation";
import { cn } from "@/libs/utils";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { showError, showSuccess } from "@/libs/toast";
import { internalEndpoints } from "@/libs/api/internal-endpoint";
import { useUnlinkGitHubAccount } from "@/hooks/use-github-repositories";
import { SectionHeader, SettingCard } from "./settings-shared";

export function AccountSection({ username, email }: { username: string; email: string }) {
  const { t } = useTranslation();
  const { data: user } = useMe();
  const queryClient = useQueryClient();
  const [showDisconnectDialog, setShowDisconnectDialog] = useState(false);
  const [showAvatarDialog, setShowAvatarDialog] = useState(false);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [zoom, setZoom] = useState(1);
  const [offset, setOffset] = useState({ x: 0, y: 0 });
  const [dragging, setDragging] = useState(false);
  const [dragStart, setDragStart] = useState({ x: 0, y: 0 });
  const fileInputRef = useRef<HTMLInputElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const unlinkGithub = useUnlinkGitHubAccount();
  const [localUsername, setLocalUsername] = useState(username);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  const saveProfileMutation = useMutation({
    mutationFn: async (newUsername: string) => {
      const res = await fetch("/api/users/me", {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username: newUsername }),
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.error?.message || "Failed to save");
      }
      return res.json();
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: meKeys.all });
      showSuccess(t("settings.account.profileUpdated"));
    },
    onError: () => {
      showError(t("toast.error"), t("settings.account.saveFailed") || "Failed to update profile");
    },
  });

  const changePasswordMutation = useMutation({
    mutationFn: async (data: { current_password: string; new_password: string }) => {
      const res = await fetch("/api/auth/password", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data),
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.error?.message || "Failed to change password");
      }
      return res.json();
    },
    onSuccess: () => {
      showSuccess(t("settings.account.passwordChanged"));
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
    },
    onError: (err) => {
      showError(t("toast.error"), err.message);
    },
  });

  const isGithubLinked = user?.has_github_linked ?? false;
  const githubUsername = user?.github_username;
  const githubEmail = user?.github_email;



  const handleFileSelect = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (file.size > 2 * 1024 * 1024) {
      showError(t("toast.error"), t("settings.account.avatarTooLarge"));
      return;
    }

    if (!["image/jpeg", "image/png", "image/gif", "image/webp"].includes(file.type)) {
      showError(t("toast.error"), t("settings.account.avatarInvalidType"));
      return;
    }

    const url = URL.createObjectURL(file);
    setPreviewUrl(url);
    setSelectedFile(file);
    setZoom(1);
    setOffset({ x: 0, y: 0 });
    setShowAvatarDialog(true);

    if (fileInputRef.current) fileInputRef.current.value = "";
  }, [t]);

  const handleConfirmAvatar = async () => {
    if (!selectedFile || !canvasRef.current) return;
    setUploading(true);
    try {
      const canvas = canvasRef.current;
      const ctx = canvas.getContext("2d");
      if (!ctx) return;

      const size = 200;
      canvas.width = size;
      canvas.height = size;

      const img = new Image();
      img.src = previewUrl!;
      await new Promise((resolve) => { img.onload = resolve; });

      const scale = zoom;
      const sw = img.width * scale;
      const sh = img.height * scale;
      const sx = (img.width - sw) / 2 + offset.x / scale * -1;
      const sy = (img.height - sh) / 2 + offset.y / scale * -1;

      ctx.clearRect(0, 0, size, size);
      ctx.beginPath();
      ctx.arc(size / 2, size / 2, size / 2, 0, Math.PI * 2);
      ctx.clip();
      ctx.drawImage(img, sx, sy, sw, sh, 0, 0, size, size);

      canvas.toBlob(async (blob) => {
        if (!blob) return;
        const formData = new FormData();
        formData.append("file", blob, "avatar.jpg");
        try {
          const res = await fetch("/api/users/avatar", { method: "POST", body: formData });
          const data = await res.json();
          if (res.ok) {
            showSuccess(t("settings.account.avatarUploaded"));
            queryClient.invalidateQueries({ queryKey: meKeys.all });
            setShowAvatarDialog(false);
          } else {
            showError(t("toast.error"), data.error?.message || "Upload failed");
          }
        } catch {
          showError(t("toast.error"), "Upload failed");
        } finally {
          setUploading(false);
        }
      }, "image/jpeg", 0.9);
    } catch {
      showError(t("toast.error"), "Upload failed");
      setUploading(false);
    }
  };

  const handleCancelAvatar = () => {
    setShowAvatarDialog(false);
    if (previewUrl) {
      URL.revokeObjectURL(previewUrl);
      setPreviewUrl(null);
    }
    setSelectedFile(null);
    setZoom(1);
    setOffset({ x: 0, y: 0 });
  };

  const onDragStart = (e: React.MouseEvent | React.TouchEvent) => {
    const clientX = "touches" in e ? e.touches[0].clientX : e.clientX;
    const clientY = "touches" in e ? e.touches[0].clientY : e.clientY;
    setDragging(true);
    setDragStart({ x: clientX - offset.x, y: clientY - offset.y });
  };

  const clampOffset = (x: number, y: number) => {
    const containerSize = 256;
    const overflow = ((zoom - 1) * containerSize) / 2;
    return {
      x: Math.max(-overflow, Math.min(overflow, x)),
      y: Math.max(-overflow, Math.min(overflow, y)),
    };
  };

  const onDragMove = (e: React.MouseEvent | React.TouchEvent) => {
    if (!dragging) return;
    const clientX = "touches" in e ? e.touches[0].clientX : e.clientX;
    const clientY = "touches" in e ? e.touches[0].clientY : e.clientY;
    setOffset(clampOffset(clientX - dragStart.x, clientY - dragStart.y));
  };

  const onDragEnd = () => setDragging(false);

  const avatarSrc = user?.avatar_url
    ? `${process.env.BACKEND_API_URL || "http://localhost:8000"}${user.avatar_url}`
    : undefined;

  const initials = username ? username.charAt(0).toUpperCase() : "?";
  const createdAt = user?.created_at
    ? new Date(user.created_at).toLocaleDateString(undefined, { year: "numeric", month: "long" })
    : null;
  const roleDisplay = user?.role === "admin" ? "Admin" : "Member";

  return (
    <div className="space-y-5">
      <SectionHeader title={t("settings.account.title")} description={t("settings.account.description")} />

      <SettingCard title={t("settings.account.profileInfo")}>
        <div className="flex items-center gap-4 mb-4">
          <div className="relative group">
            <Avatar className="h-14 w-14 border-2 border-border">
              <AvatarImage src={avatarSrc} alt={username} />
              <AvatarFallback className="bg-primary/10 text-primary text-lg font-semibold">
                {initials}
              </AvatarFallback>
            </Avatar>
            <button
              onClick={() => fileInputRef.current?.click()}
              className="absolute inset-0 flex items-center justify-center rounded-full bg-background/60 opacity-0 group-hover:opacity-100 transition-opacity cursor-pointer"
            >
              <Camera className="size-4 text-foreground" />
            </button>
            <input
              ref={fileInputRef}
              type="file"
              accept="image/jpeg,image/png,image/gif,image/webp"
              onChange={handleFileSelect}
              className="hidden"
            />
          </div>
          <div className="min-w-0 flex-1">
            <div className="text-[15px] font-semibold truncate">{username}</div>
            <div className="text-[13px] text-muted-foreground truncate">{email}</div>
            <div className="flex items-center gap-3 mt-1.5 text-[11px] text-muted-foreground">
              {createdAt && (
                <div className="flex items-center gap-1">
                  <Calendar className="size-3" />
                  {t("settings.account.memberSince")} {createdAt}
                </div>
              )}
              <div className="flex items-center gap-1">
                <ShieldCheck className={cn("size-3", user?.role === "admin" && "text-primary")} />
                {roleDisplay}
              </div>
            </div>
          </div>
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div className="space-y-1.5">
            <label className="text-[12px] text-muted-foreground" htmlFor="settings-username">{t("settings.account.username")}</label>
            <Input id="settings-username" value={localUsername} onChange={(e) => setLocalUsername(e.target.value)} className="h-8 text-[13px]" />
          </div>
          <div className="space-y-1.5">
            <label className="text-[12px] text-muted-foreground" htmlFor="settings-email">{t("settings.account.email")}</label>
            <Input id="settings-email" defaultValue={email} disabled className="h-8 text-[13px]" />
          </div>
        </div>
        <Button
          className="cursor-pointer h-8 text-[13px] mt-3"
          onClick={() => saveProfileMutation.mutate(localUsername)}
          disabled={saveProfileMutation.isPending || localUsername === username}
        >
          {saveProfileMutation.isPending ? t("settings.account.saving") || "Saving..." : t("settings.account.saveChanges")}
        </Button>
      </SettingCard>

      <SettingCard title={t("settings.account.connectedAccounts")}>
        <div className={cn(
          "flex items-center justify-between rounded-xl border p-3 transition-colors",
          isGithubLinked ? "border-border/50 bg-muted/20" : "border-dashed border-border/60 bg-muted/10"
        )}>
          <div className="flex items-center gap-3">
            <div className={cn(
              "h-10 w-10 rounded-lg flex items-center justify-center",
              isGithubLinked ? "bg-foreground/5" : "bg-muted/60"
            )}>
              <Github className={cn("size-5", isGithubLinked ? "text-foreground" : "text-muted-foreground/50")} />
            </div>
            <div>
              <div className="text-[13px] font-medium flex items-center gap-2">
                GitHub
                {isGithubLinked && (
                  <span className="flex items-center gap-1 text-[11px] text-emerald-600 dark:text-emerald-400 font-normal">
                    <Check className="size-3" />
                    {t("settings.account.connected")}
                  </span>
                )}
              </div>
              {isGithubLinked && githubUsername && (
                <div className="text-[12px] text-muted-foreground mt-0.5">
                  @{githubUsername}
                  {githubEmail && <span className="ml-2 opacity-60">{githubEmail}</span>}
                </div>
              )}
              {!isGithubLinked && (
                <div className="text-[12px] text-muted-foreground mt-0.5">
                  {t("settings.account.githubNotConnected")}
                </div>
              )}
            </div>
          </div>
          {isGithubLinked ? (
            <div className="flex items-center gap-1.5">
              <Button
                variant="outline"
                size="sm"
                className="h-7 text-[12px] gap-1.5 rounded-lg cursor-pointer"
                asChild
              >
                <a href={`https://github.com/${githubUsername}`} target="_blank" rel="noreferrer">
                  <ExternalLink className="size-3" />
                  {t("settings.account.viewProfile")}
                </a>
              </Button>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setShowDisconnectDialog(true)}
                className="h-7 text-[12px] gap-1.5 rounded-lg cursor-pointer text-muted-foreground hover:text-destructive hover:bg-destructive/10"
              >
                <Unplug className="size-3" />
                {t("settings.account.disconnectGithub")}
              </Button>
            </div>
          ) : (
            <Button
              size="sm"
              className="h-7 text-[12px] gap-1.5 rounded-lg cursor-pointer"
              asChild
            >
              <a href={internalEndpoints.auth.githubOAuth} target="_self">
                <Github className="size-3" />
                {t("settings.account.connectGithub")}
              </a>
            </Button>
          )}
        </div>
      </SettingCard>

      <SettingCard title={t("settings.account.changePassword")}>
        <div className="flex items-center gap-2 mb-3 text-[13px] font-medium text-muted-foreground">
          <Lock className="size-3.5" />
          {t("settings.account.changePassword")}
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div className="space-y-1.5 col-span-2">
            <label className="text-[12px] text-muted-foreground">{t("settings.account.currentPassword")}</label>
            <Input type="password" value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} className="h-8 text-[13px]" />
          </div>
          <div className="space-y-1.5">
            <label className="text-[12px] text-muted-foreground">{t("settings.account.newPassword")}</label>
            <Input type="password" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} className="h-8 text-[13px]" />
          </div>
          <div className="space-y-1.5">
            <label className="text-[12px] text-muted-foreground">{t("settings.account.confirmNewPassword")}</label>
            <Input type="password" value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} className="h-8 text-[13px]" />
          </div>
        </div>
        <p className="text-[11px] text-muted-foreground mt-2">{t("settings.account.passwordHint")}</p>
        <Button
          variant="outline"
          className="cursor-pointer h-8 text-[13px] mt-3"
          onClick={() => {
            if (newPassword !== confirmPassword) {
              showError(t("toast.error"), t("settings.account.passwordMismatch"));
              return;
            }
            if (newPassword.length < 8) {
              showError(t("toast.error"), t("settings.account.passwordTooShort"));
              return;
            }
            changePasswordMutation.mutate({
              current_password: currentPassword,
              new_password: newPassword,
            });
          }}
          disabled={changePasswordMutation.isPending || !currentPassword || !newPassword}
        >
          {changePasswordMutation.isPending ? t("settings.account.updating") || "Updating..." : t("settings.account.updatePassword")}
        </Button>
      </SettingCard>

      <Dialog open={showAvatarDialog} onOpenChange={(open) => { if (!open) handleCancelAvatar(); }}>
        <DialogContent className="sm:max-w-sm">
          <DialogHeader>
            <DialogTitle>{t("settings.account.changeAvatar")}</DialogTitle>
            <DialogDescription>{t("settings.account.changeAvatarDesc")}</DialogDescription>
          </DialogHeader>
          <div className="flex flex-col items-center gap-4 py-2">
            <div
              className="relative w-64 h-64 rounded-xl overflow-hidden bg-muted select-none cursor-move"
              onMouseDown={onDragStart}
              onMouseMove={onDragMove}
              onMouseUp={onDragEnd}
              onMouseLeave={onDragEnd}
              onTouchStart={onDragStart}
              onTouchMove={onDragMove}
              onTouchEnd={onDragEnd}
            >
              {previewUrl && (
                <>
                  <img
                    src={previewUrl}
                    alt="Preview"
                    draggable={false}
                    className="absolute inset-0 w-full h-full select-none pointer-events-none"
                    style={{
                      objectFit: "cover",
                      transform: `scale(${zoom}) translate(${offset.x / zoom}px, ${offset.y / zoom}px)`,
                    }}
                  />
                  <svg className="absolute inset-0 w-full h-full pointer-events-none">
                    <defs>
                      <mask id="circle-mask">
                        <rect width="100%" height="100%" fill="white" />
                        <circle cx="50%" cy="50%" r="90" fill="black" />
                      </mask>
                    </defs>
                    <rect width="100%" height="100%" fill="rgba(0,0,0,0.55)" mask="url(#circle-mask)" />
                    <circle cx="50%" cy="50%" r="90" fill="none" stroke="rgba(255,255,255,0.3)" strokeWidth="1.5" />
                  </svg>
                </>
              )}
            </div>
            <div className="w-full space-y-2">
              <div className="flex items-center justify-between text-[12px] text-muted-foreground">
                <span>{t("settings.account.zoom")}</span>
                <span>{Math.round(zoom * 100)}%</span>
              </div>
              <input
                type="range"
                min={1}
                max={3}
                step={0.05}
                value={zoom}
                onChange={(e) => {
                  const z = Number(e.target.value);
                  setZoom(z);
                  setOffset((prev) => clampOffset(prev.x, prev.y));
                }}
                className="w-full accent-primary h-1.5"
              />
            </div>
            <div className="text-[11px] text-muted-foreground text-center">
              {t("settings.account.dragHint")}
            </div>
            <canvas ref={canvasRef} className="hidden" />
          </div>
          <DialogFooter className="gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={handleCancelAvatar}
              disabled={uploading}
              className="cursor-pointer"
            >
              <X className="size-3.5 mr-1" />
              {t("settings.account.cancel")}
            </Button>
            <Button
              size="sm"
              onClick={handleConfirmAvatar}
              disabled={uploading}
              className="cursor-pointer"
            >
              {uploading ? (
                <>
                  <RefreshCcw className="size-3.5 mr-1 animate-spin" />
                  {t("settings.account.uploading")}
                </>
              ) : (
                <>
                  <Upload className="size-3.5 mr-1" />
                  {t("settings.account.confirmUpload")}
                </>
              )}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <AlertDialog open={showDisconnectDialog} onOpenChange={setShowDisconnectDialog}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>{t("settings.account.disconnectGithubConfirm")}</AlertDialogTitle>
            <AlertDialogDescription>
              {t("settings.account.disconnectGithubDesc")}
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel
              disabled={unlinkGithub.isPending}
              className="cursor-pointer"
            >
              {t("settings.account.disconnectGithubCancel")}
            </AlertDialogCancel>
            <AlertDialogAction
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90 cursor-pointer"
              disabled={unlinkGithub.isPending}
              onClick={() => {
                unlinkGithub.mutate(undefined, {
                  onSuccess: () => setShowDisconnectDialog(false),
                });
              }}
            >
              {unlinkGithub.isPending ? (
                <>
                  <RefreshCcw className="mr-2 h-4 w-4 animate-spin" />
                  ...
                </>
              ) : t("settings.account.disconnectGithubConfirmBtn")}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
