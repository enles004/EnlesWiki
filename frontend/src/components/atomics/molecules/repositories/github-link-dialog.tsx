"use client";

import { useState } from "react";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Field, FieldLabel } from "@/components/ui/field";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";
import { showError } from "@/libs/toast";
import { ExternalLink, Github, ChevronDown } from "lucide-react";
import { useLinkGitHubAccount } from "@/hooks/use-github-repositories";
import { useTranslation } from "@/i18n/use-translation";
import { internalEndpoints } from "@/libs/api/internal-endpoint";
import { cn } from "@/libs/utils";

type GitHubLinkDialogProps = {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onSuccess: () => void;
  required?: boolean;
};

export function GitHubLinkDialog({
  open,
  onOpenChange,
  onSuccess,
  required = false,
}: GitHubLinkDialogProps) {
  const [token, setToken] = useState("");
  const [showAdvanced, setShowAdvanced] = useState(false);
  const { t } = useTranslation();
  const linkMutation = useLinkGitHubAccount();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token.trim()) {
      showError(t("toast.error"), t("githubLink.error.noToken"));
      return;
    }

    try {
      await linkMutation.mutateAsync(token);
      setToken("");
      onOpenChange(false);
      onSuccess();
    } catch (error) {
      // Error is handled by the hook
    }
  };

  const handleOAuth = () => {
    const returnUrl = window.location.pathname + window.location.search;
    window.location.href = `${internalEndpoints.auth.githubOAuth}?return_url=${encodeURIComponent(returnUrl)}`;
  };

  return (
    <Dialog open={open} onOpenChange={required ? undefined : onOpenChange}>
      <DialogContent showCloseButton={!required}>
        <DialogHeader>
          <DialogTitle>{t("repositories.linkGithubAccount")}</DialogTitle>
          <DialogDescription>
            {t("githubLink.description.line1")}
            {t("githubLink.description.line2")}
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-4 py-4">
          <Button
            onClick={handleOAuth}
            className="w-full h-10 gap-2 rounded-lg text-[14px]"
            size="lg"
          >
            <Github className="size-4" />
            {t("githubLink.connectWithGithub")}
          </Button>

          <div className="relative">
            <div className="absolute inset-0 flex items-center">
              <span className="w-full border-t" />
            </div>
            <div className="relative flex justify-center text-xs uppercase">
              <span className="bg-background px-2 text-muted-foreground">
                or
              </span>
            </div>
          </div>

          <Collapsible open={showAdvanced} onOpenChange={setShowAdvanced}>
            <CollapsibleTrigger asChild>
              <Button
                variant="ghost"
                size="sm"
                className="w-full h-8 gap-2 text-[13px] text-muted-foreground hover:text-foreground"
              >
                <ChevronDown className={cn("size-3.5 transition-transform", showAdvanced && "rotate-180")} />
                {t("githubLink.advanced")}
              </Button>
            </CollapsibleTrigger>
            <CollapsibleContent>
              <form onSubmit={handleSubmit} className="space-y-4 pt-2 pb-1">
                <Field>
                  <FieldLabel>{t("githubLink.tokenLabel")}</FieldLabel>
                  <Input
                    type="password"
                    placeholder={t("githubLink.tokenPlaceholder")}
                    value={token}
                    onChange={(e) => setToken(e.target.value)}
                    disabled={linkMutation.isPending}
                    className="h-8 rounded-lg text-[13px]"
                  />
                </Field>
                <div className="text-sm text-muted-foreground">
                  <p className="mb-2">
                    {t("githubLink.noTokenHelp")}
                  </p>
                  <a
                    href="https://github.com/settings/tokens/new?scopes=repo"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 text-primary hover:underline"
                  >
                    {t("githubLink.settingsLink")}
                    <ExternalLink className="size-3" />
                  </a>
                </div>
                <DialogFooter>
                  <Button type="submit" disabled={linkMutation.isPending}>
                    {linkMutation.isPending ? t("githubLink.linking") : t("githubLink.linkAccount")}
                  </Button>
                </DialogFooter>
              </form>
            </CollapsibleContent>
          </Collapsible>
        </div>
      </DialogContent>
    </Dialog>
  );
}

