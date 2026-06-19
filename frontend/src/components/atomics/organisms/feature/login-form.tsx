"use client";
import { zodResolver } from "@hookform/resolvers/zod";
import { cn } from "@/libs/utils";
import { Button } from "@/components/ui/button";
import {
  Field,
  FieldGroup,
  FieldLabel,
  FieldSeparator,
} from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { useAuthStore } from "@/stores/auth-store";
import { useEffect, useState } from "react";
import { showSuccess } from "@/libs/toast";
import { DEFAULT_PAGE_PATH } from "@/config/menu-config";
import { useLogin } from "@/hooks/use-auth";
import { useForm, useWatch } from "react-hook-form";
import { LoginFormData, loginSchema } from "@/schemas/auth.schema";
import { Eye, EyeOff, Bird, Mail, Lock, Loader2 } from "lucide-react";
import { useTranslation } from "@/i18n/use-translation";

const fontDisplay = `"Recursive", system-ui, sans-serif`;
const fontMono    = `"Recursive", ui-monospace, monospace`;

export function LoginForm({
  className,
  ...props
}: React.ComponentProps<"form">) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { t } = useTranslation();
  const { user, isAuthenticated, isHydrated } = useAuthStore();

  const [subtitle, setSubtitle] = useState("");

  useEffect(() => {
    if (
      typeof window !== "undefined" &&
      sessionStorage.getItem("justLoggedOut") === "1"
    ) {
      showSuccess(t("toast.loggedOutSuccessfully"));
      sessionStorage.removeItem("justLoggedOut");
    }
  }, []);

  useEffect(() => {
    const words = [
      "Bonjour", "Bonsoir", "Bienvenue", "Salut", "Sourire", "Étoile", "Rêve", "Espoir", "Amour", "Beauté",
      "Clarté", "Lumière", "Sagesse", "Pensée", "Esprit", "Raison", "Logique", "Poésie", "Harmonie", "Inspiration",
      "Création", "Génie", "Savoir", "Science", "Vérité", "Univers", "Cosmos", "Ciel", "Aube", "Crépuscule",
      "Nuit", "Horizon", "Voyage", "Chemin", "Destin", "Liberté", "Paix", "Silence", "Murmure", "Souffle",
      "Élan", "Essentiel", "Sublime", "Élégance", "Pureté", "Infini", "Éternel", "Divin", "Mystère", "Secret",
      "Magie", "Révolution", "Évolution", "Code", "Algorithme", "Réseau", "Donnée", "Intelligence", "Connaissance", "Mémoire",
      "Clé", "Écran", "Clavier", "Ligne", "Syntaxe", "Liaison", "Noyau", "Flux", "Richesse", "Trésor",
      "Force", "Puissance", "Courage", "Volonté", "Passion", "Feu", "Flamme", "Éclat", "Rayon", "Soleil",
      "Lune", "Nuage", "Pluie", "Vent", "Fleur", "Rose", "Jardin", "Source", "Racine", "Arbre",
      "Forêt", "Montagne", "Océan", "Mer", "Vague", "Rive", "Phare", "Guide", "Miroir", "Cristal",
      "Diamant", "Or", "Argent", "Émeraude", "Rubis", "Saphir", "Perle", "Trame", "Noeud", "Connexion",
      "Vecteur", "Graphe", "Encre", "Plume", "Livre", "Page", "Mot", "Verbe", "Voix", "Audace"
    ];
    const randomIndex = Math.floor(Math.random() * words.length);
    setSubtitle(words[randomIndex]);
  }, []);

  useEffect(() => {
    if (!isHydrated) return;
    if (user && isAuthenticated) {
      const encode = searchParams?.get("redirect") || "";
      let redirectPath = DEFAULT_PAGE_PATH;
      try {
        const decoded = decodeURIComponent(encode || "");
        if (
          typeof decoded === "string" &&
          decoded.startsWith("/") &&
          !decoded.startsWith("/login") &&
          !decoded.startsWith("http")
        ) {
          redirectPath = decoded;
        }
      } catch { }
      router.replace(redirectPath);
    }
  }, [user, isAuthenticated, isHydrated, router, searchParams]);
  const [showPassword, setShowPassword] = useState(false);
  const loginMutation = useLogin();

  const {
    register,
    handleSubmit,
    control,
    formState: { errors },
  } = useForm<LoginFormData>({
    resolver: zodResolver(loginSchema),
    mode: "onSubmit",
  });

  const email = useWatch({ control, name: "email" });
  const password = useWatch({ control, name: "password" });

  const isFormValid =
    email && password && email.trim() !== "" && password.trim() !== "";

  const onSubmit = (payload: LoginFormData) => {
    loginMutation.mutate(payload);
  };

  return (
    <div className="relative group">
      {/* Decorative radial border accent glow */}
      <div className="absolute -inset-px rounded-2xl bg-gradient-to-br from-primary/20 via-transparent to-primary/5 opacity-80 pointer-events-none z-0" />
      
      <div className="relative z-10 p-6 sm:p-8 bg-card/25 backdrop-blur-md border border-border/40 rounded-2xl shadow-xl flex flex-col gap-6 overflow-hidden">
        {/* Brand Bird Logo */}
        <div className="flex flex-col items-center gap-4 text-center">
          <div className="flex size-12 items-center justify-center rounded-full bg-primary/10 text-primary transition-transform duration-500 hover:scale-105">
            <Bird className="size-6 animate-pulse" />
          </div>
          
          <div className="space-y-1.5">
            <h1 
              className="text-2xl font-bold tracking-tight text-foreground"
              style={{ fontFamily: fontDisplay, fontStretch: "80%" }}
            >
              {t("login.title")}
            </h1>
            <p 
              className="text-primary text-xs uppercase tracking-[0.25em] font-semibold font-mono min-h-[30px] flex items-center justify-center animate-pulse"
              style={{ fontFamily: fontMono }}
            >
              // {subtitle || "..."}
            </p>
          </div>
        </div>

        <form
          className={cn("flex flex-col gap-5", className)}
          {...props}
          onSubmit={handleSubmit(onSubmit)}
          noValidate
        >
          <FieldGroup className="gap-5">
            {/* Email Input Field */}
            <Field className="gap-2">
              <FieldLabel 
                htmlFor="email"
                className="text-xs uppercase tracking-[0.16em] font-semibold text-muted-foreground font-mono"
                style={{ fontFamily: fontMono }}
              >
                {t("login.email")}
              </FieldLabel>
              <div className="relative">
                <Mail className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground/60" />
                <Input
                  id="email"
                  type="email"
                  placeholder={t("login.email.placeholder")}
                  autoComplete="email"
                  {...register("email")}
                  className={cn(
                    "pl-9.5 h-10 border border-border/40 rounded-xl bg-card/10 focus:bg-card/30 focus:border-primary/50 transition-all font-sans text-sm focus-visible:ring-0 focus-visible:ring-offset-0",
                    errors.email && "border-red-500/50 focus:border-red-500"
                  )}
                />
              </div>
              {errors.email && (
                <p 
                  className="text-xs text-red-500/90 font-mono tracking-wide"
                  style={{ fontFamily: fontMono }}
                >
                  {errors.email.message}
                </p>
              )}
            </Field>

            {/* Password Input Field */}
            <Field className="gap-2">
              <div className="flex items-center justify-between">
                <FieldLabel 
                  htmlFor="password"
                  className="text-xs uppercase tracking-[0.16em] font-semibold text-muted-foreground font-mono"
                  style={{ fontFamily: fontMono }}
                >
                  {t("login.password")}
                </FieldLabel>
              </div>
              <div className="relative">
                <Lock className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground/60" />
                <Input
                  id="password"
                  type={showPassword ? "text" : "password"}
                  placeholder={t("login.password.placeholder")}
                  autoComplete="current-password"
                  {...register("password")}
                  className={cn(
                    "pl-9.5 pr-10 h-10 border border-border/40 rounded-xl bg-card/10 focus:bg-card/30 focus:border-primary/50 transition-all font-sans text-sm focus-visible:ring-0 focus-visible:ring-offset-0",
                    errors.password && "border-red-500/50 focus:border-red-500"
                  )}
                />
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  className="absolute right-1 top-1/2 -translate-y-1/2 h-8 w-8 p-0 text-muted-foreground/60 hover:text-foreground hover:bg-transparent cursor-pointer"
                  onClick={() => setShowPassword(!showPassword)}
                >
                  {showPassword ? (
                    <EyeOff className="h-4 w-4" />
                  ) : (
                    <Eye className="h-4 w-4" />
                  )}
                </Button>
              </div>
              {errors.password && (
                <p 
                  className="text-xs text-red-500/90 font-mono tracking-wide"
                  style={{ fontFamily: fontMono }}
                >
                  {errors.password.message}
                </p>
              )}
            </Field>

            {/* Submit Button */}
            <Field className="pt-2">
              <Button
                type="submit"
                disabled={!isFormValid || loginMutation.isPending}
                className={cn(
                  "w-full h-10 cursor-pointer rounded-xl bg-primary text-primary-foreground hover:opacity-90 font-mono text-xs uppercase tracking-[0.18em] font-bold shadow-md shadow-primary/10 transition-all duration-300",
                  (!isFormValid || loginMutation.isPending) && "opacity-50 cursor-not-allowed"
                )}
              >
                {loginMutation.isPending ? (
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                ) : null}
                {loginMutation.isPending ? t("login.submitting") : t("login.submit")}
              </Button>
            </Field>

            <FieldSeparator className="flex justify-between border-t border-border/20 pt-4 mt-1 font-mono text-xs">
              <Link
                href="/forgot_password"
                className="text-muted-foreground hover:text-primary transition-colors duration-200 tracking-wide underline-offset-4 hover:underline"
              >
                {t("login.forgotPassword")}
              </Link>
            </FieldSeparator>
          </FieldGroup>
        </form>
      </div>
    </div>
  );
}
