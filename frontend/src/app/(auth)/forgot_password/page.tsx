"use client";

import { useState, useEffect, useRef } from "react";
import { useRouter } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import {
  ArrowLeft,
  Loader2,
  Mail,
  ShieldCheck,
  KeyRound,
  CheckCircle2,
  Bird,
} from "lucide-react";
import { toast } from "sonner";
import { useForgotPassword } from "@/hooks/use-forgot-password";
import { useTranslation } from "@/i18n/use-translation";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  InputOTP,
  InputOTPGroup,
  InputOTPSeparator,
  InputOTPSlot,
} from "@/components/ui/input-otp";
import { cn } from "@/libs/utils";

type Step = "EMAIL" | "OTP" | "PASSWORD" | "SUCCESS";

const fontDisplay = `"Recursive", system-ui, sans-serif`;
const fontMono    = `"Recursive", ui-monospace, monospace`;

const STEPS: { key: Step; icon: React.ElementType; label: string }[] = [
  { key: "EMAIL", icon: Mail, label: "forgotPassword.step.email" },
  { key: "OTP", icon: ShieldCheck, label: "forgotPassword.step.verify" },
  { key: "PASSWORD", icon: KeyRound, label: "forgotPassword.step.reset" },
  { key: "SUCCESS", icon: CheckCircle2, label: "forgotPassword.step.done" },
];

const slideVariants = {
  enter: (direction: number) => ({
    x: direction > 0 ? 80 : -80,
    opacity: 0,
  }),
  center: { x: 0, opacity: 1 },
  exit: (direction: number) => ({
    x: direction > 0 ? -80 : 80,
    opacity: 0,
  }),
};

export default function ForgotPasswordPage() {
  const router = useRouter();
  const { t } = useTranslation();
  const [step, setStep] = useState<Step>("EMAIL");
  const [email, setEmail] = useState("");
  const [otp, setOtp] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [resetToken, setResetToken] = useState("");
  const [direction, setDirection] = useState(1);
  const [countdown, setCountdown] = useState(0);

  const { forgotPassword, verifyOtp, resetPassword } = useForgotPassword({
    onEmailSuccess: () => {
      setDirection(1);
      setStep("OTP");
      setCountdown(60);
    },
    onOtpSuccess: (token) => {
      setResetToken(token);
      setDirection(1);
      setStep("PASSWORD");
    },
    onPasswordSuccess: () => {
      setDirection(1);
      setStep("SUCCESS");
    },
  });

  useEffect(() => {
    if (countdown > 0) {
      const timer = setTimeout(() => setCountdown(countdown - 1), 1000);
      return () => clearTimeout(timer);
    }
  }, [countdown]);

  const handleResend = () => {
    if (countdown > 0) return;
    forgotPassword.mutate(email, {
      onSuccess: () => {
        setCountdown(60);
        toast.success(t("forgotPassword.codeResent"));
      },
    });
  };

  const goBack = () => {
    setDirection(-1);
    router.push("/login");
  };

  const stepIndex = STEPS.findIndex((s) => s.key === step);

  return (
    <div className="flex w-full items-center justify-center p-1 relative z-10">
      <div className="w-full max-w-[420px] space-y-6">
        
        {/* Page Header */}
        <div className="flex flex-col items-center gap-4 text-center">
          {/* Branded primary bird logo */}
          <div className="flex size-12 items-center justify-center rounded-full bg-primary/10 text-primary transition-transform duration-500 hover:scale-105">
            <Bird className="size-6 animate-pulse" />
          </div>
          <div className="space-y-1.5">
            <h1 
              className="text-2xl font-bold tracking-tight text-foreground"
              style={{ fontFamily: fontDisplay, fontStretch: "80%" }}
            >
              {step === "EMAIL" && t("forgotPassword.title.email")}
              {step === "OTP" && t("forgotPassword.title.otp")}
              {step === "PASSWORD" && t("forgotPassword.resetPassword")}
              {step === "SUCCESS" && t("forgotPassword.title.success")}
            </h1>
            <p className="text-sm text-muted-foreground leading-relaxed max-w-[320px] mx-auto text-balance">
              {step === "EMAIL" && t("forgotPassword.subtitle.email")}
              {step === "OTP" && (
                <>
                  {t("forgotPassword.subtitle.otp")}{" "}
                  <span className="font-semibold text-foreground break-all">{email}</span>
                </>
              )}
              {step === "PASSWORD" && t("forgotPassword.subtitle.password")}
              {step === "SUCCESS" && t("forgotPassword.subtitle.success")}
            </p>
          </div>
        </div>

        {/* Steps Breadcrumb */}
        {step !== "SUCCESS" && (
          <div className="flex items-center justify-center gap-1 font-mono text-xs uppercase">
            {STEPS.filter((s) => s.key !== "SUCCESS").map((s, i) => {
              const Icon = s.icon;
              const isActive = STEPS[i].key === step;
              const isDone = i < stepIndex;
              return (
                <div key={s.key} className="flex items-center gap-1">
                  {i > 0 && (
                    <div
                      className={cn(
                        "w-4 sm:w-6 h-px transition-colors duration-300",
                        isDone ? "bg-primary" : "bg-border/40"
                      )}
                    />
                  )}
                  <div
                    className={cn(
                      "flex items-center gap-1.5 px-2 py-1.5 rounded-lg text-xs transition-all duration-300 font-semibold tracking-wider",
                      isActive
                        ? "bg-primary/10 text-primary"
                        : isDone
                          ? "text-primary/70"
                          : "text-muted-foreground/60"
                    )}
                  >
                    <Icon className="h-3.5 w-3.5" />
                    <span className="hidden sm:inline">{t(s.label)}</span>
                  </div>
                </div>
              );
            })}
          </div>
        )}

        {/* Glassmorphic Panel Container */}
        <div className="relative group">
          {/* Border accent glow */}
          <div className="absolute -inset-px rounded-2xl bg-gradient-to-br from-primary/20 via-transparent to-primary/5 opacity-80 pointer-events-none z-0" />

          <div className="relative z-10 rounded-2xl border border-border/40 bg-card/25 backdrop-blur-md overflow-hidden shadow-xl">
            <div className="relative overflow-hidden">
              <AnimatePresence mode="wait" custom={direction}>
                {step === "EMAIL" && (
                  <StepWrapper key="email" direction={direction}>
                    <form
                      onSubmit={(e) => {
                        e.preventDefault();
                        if (!email) return;
                        forgotPassword.mutate(email);
                      }}
                      className="p-6 sm:p-8 space-y-5"
                    >
                      <div className="space-y-2">
                        <label
                          htmlFor="fp-email"
                          className="text-xs uppercase tracking-[0.16em] font-semibold text-muted-foreground font-mono"
                          style={{ fontFamily: fontMono }}
                        >
                          {t("forgotPassword.emailLabel")}
                        </label>
                        <div className="relative">
                          <Mail className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground/60" />
                          <Input
                            id="fp-email"
                            type="email"
                            placeholder={t("forgotPassword.emailPlaceholder")}
                            value={email}
                            onChange={(e) => setEmail(e.target.value)}
                            required
                            disabled={forgotPassword.isPending}
                            autoFocus
                            className="pl-9.5 h-10 border border-border/40 rounded-xl bg-card/10 focus:bg-card/30 focus:border-primary/50 transition-all font-sans text-sm focus-visible:ring-0 focus-visible:ring-offset-0"
                          />
                        </div>
                      </div>
                      <Button
                        type="submit"
                        className={cn(
                          "w-full h-10 cursor-pointer rounded-xl bg-primary text-primary-foreground hover:opacity-90 font-mono text-xs uppercase tracking-[0.18em] font-bold shadow-md shadow-primary/10 transition-all duration-300",
                          (forgotPassword.isPending || !email.trim()) && "opacity-50 cursor-not-allowed"
                        )}
                        disabled={forgotPassword.isPending || !email.trim()}
                      >
                        {forgotPassword.isPending && (
                          <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                        )}
                        {t("forgotPassword.sendCode")}
                      </Button>
                    </form>
                  </StepWrapper>
                )}

                {step === "OTP" && (
                  <StepWrapper key="otp" direction={direction}>
                    <form
                      onSubmit={(e) => {
                        e.preventDefault();
                        if (otp.length !== 6) return;
                        verifyOtp.mutate({ email, otp });
                      }}
                      className="p-6 sm:p-8 space-y-6"
                    >
                      <div className="flex flex-col items-center justify-center space-y-4">
                        <InputOTP
                          maxLength={6}
                          value={otp}
                          onChange={setOtp}
                          disabled={verifyOtp.isPending}
                        >
                          <InputOTPGroup className="gap-1.5">
                            <InputOTPSlot index={0} className="rounded-xl border-border/40 focus:border-primary/50 bg-card/10 h-11 w-11 text-base" />
                            <InputOTPSlot index={1} className="rounded-xl border-border/40 focus:border-primary/50 bg-card/10 h-11 w-11 text-base" />
                            <InputOTPSlot index={2} className="rounded-xl border-border/40 focus:border-primary/50 bg-card/10 h-11 w-11 text-base" />
                          </InputOTPGroup>
                          <InputOTPSeparator className="opacity-40" />
                          <InputOTPGroup className="gap-1.5">
                            <InputOTPSlot index={3} className="rounded-xl border-border/40 focus:border-primary/50 bg-card/10 h-11 w-11 text-base" />
                            <InputOTPSlot index={4} className="rounded-xl border-border/40 focus:border-primary/50 bg-card/10 h-11 w-11 text-base" />
                            <InputOTPSlot index={5} className="rounded-xl border-border/40 focus:border-primary/50 bg-card/10 h-11 w-11 text-base" />
                          </InputOTPGroup>
                        </InputOTP>
                        
                        <Button
                          type="button"
                          variant="link"
                          size="sm"
                          onClick={handleResend}
                          disabled={forgotPassword.isPending || countdown > 0}
                          className="cursor-pointer text-xs font-mono text-muted-foreground hover:text-primary transition-colors tracking-wide underline-offset-4 hover:underline"
                        >
                          {countdown > 0
                            ? t("forgotPassword.resendCodeCountdown", { countdown })
                            : t("forgotPassword.resendCode")}
                        </Button>
                      </div>
                      <Button
                        type="submit"
                        className={cn(
                          "w-full h-10 cursor-pointer rounded-xl bg-primary text-primary-foreground hover:opacity-90 font-mono text-xs uppercase tracking-[0.18em] font-bold shadow-md shadow-primary/10 transition-all duration-300",
                          (verifyOtp.isPending || otp.length !== 6) && "opacity-50 cursor-not-allowed"
                        )}
                        disabled={verifyOtp.isPending || otp.length !== 6}
                      >
                        {verifyOtp.isPending && (
                          <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                        )}
                        {t("forgotPassword.verifyCode")}
                      </Button>
                    </form>
                  </StepWrapper>
                )}

                {step === "PASSWORD" && (
                  <StepWrapper key="password" direction={direction}>
                    <form
                      onSubmit={(e) => {
                        e.preventDefault();
                        if (newPassword.length < 8) {
                          toast.error(t("forgotPassword.passwordTooShort"));
                          return;
                        }
                        resetPassword.mutate({ token: resetToken, newPassword });
                      }}
                      className="p-6 sm:p-8 space-y-5"
                    >
                      <div className="space-y-2">
                        <label
                          htmlFor="fp-password"
                          className="text-xs uppercase tracking-[0.16em] font-semibold text-muted-foreground font-mono"
                          style={{ fontFamily: fontMono }}
                        >
                          {t("forgotPassword.newPasswordLabel")}
                        </label>
                        <div className="relative">
                          <KeyRound className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground/60" />
                          <Input
                            id="fp-password"
                            type="password"
                            placeholder={t("forgotPassword.newPasswordPlaceholder")}
                            value={newPassword}
                            onChange={(e) => setNewPassword(e.target.value)}
                            required
                            disabled={resetPassword.isPending}
                            autoFocus
                            className="pl-9.5 h-10 border border-border/40 rounded-xl bg-card/10 focus:bg-card/30 focus:border-primary/50 transition-all font-sans text-sm focus-visible:ring-0 focus-visible:ring-offset-0"
                          />
                        </div>
                        <p className="text-xs text-muted-foreground/60 leading-relaxed">
                          {t("forgotPassword.passwordHint")}
                        </p>
                      </div>
                      <Button
                        type="submit"
                        className={cn(
                          "w-full h-10 cursor-pointer rounded-xl bg-primary text-primary-foreground hover:opacity-90 font-mono text-xs uppercase tracking-[0.18em] font-bold shadow-md shadow-primary/10 transition-all duration-300",
                          (resetPassword.isPending || newPassword.length < 8) && "opacity-50 cursor-not-allowed"
                        )}
                        disabled={resetPassword.isPending || newPassword.length < 8}
                      >
                        {resetPassword.isPending && (
                          <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                        )}
                        {t("forgotPassword.resetPassword")}
                      </Button>
                    </form>
                  </StepWrapper>
                )}

                {step === "SUCCESS" && (
                  <StepWrapper key="success" direction={direction}>
                    <div className="p-6 sm:p-8 flex flex-col items-center gap-5">
                      <motion.div
                        initial={{ scale: 0 }}
                        animate={{ scale: 1 }}
                        transition={{ type: "spring", stiffness: 200, damping: 15 }}
                      >
                        <CheckCircle2 className="h-14 w-14 text-green-400 filter drop-shadow-[0_0_8px_rgba(74,222,128,0.15)]" />
                      </motion.div>
                      <p className="text-sm text-muted-foreground/80 text-center leading-relaxed max-w-[280px]">
                        {t("forgotPassword.successMessage")}
                      </p>
                      <Button
                        className="w-full h-10 cursor-pointer rounded-xl bg-primary text-primary-foreground hover:opacity-90 font-mono text-xs uppercase tracking-[0.18em] font-bold shadow-md shadow-primary/10 transition-all duration-300"
                        onClick={() => router.push("/login")}
                      >
                        {t("forgotPassword.backToLogin")}
                      </Button>
                    </div>
                  </StepWrapper>
                )}
              </AnimatePresence>
            </div>

            {step !== "SUCCESS" && (
              <div className="flex justify-center border-t border-border/20 p-3 bg-muted/10 font-mono text-xs">
                <Button
                  variant="ghost"
                  size="sm"
                  className="cursor-pointer text-muted-foreground hover:text-primary transition-colors text-xs gap-2"
                  onClick={goBack}
                >
                  <ArrowLeft className="h-3.5 w-3.5" />
                  {t("forgotPassword.backToLogin")}
                </Button>
              </div>
            )}
          </div>
        </div>

      </div>
    </div>
  );
}

function StepWrapper({
  children,
  direction,
}: {
  children: React.ReactNode;
  direction: number;
}) {
  return (
    <motion.div
      custom={direction}
      variants={slideVariants}
      initial="enter"
      animate="center"
      exit="exit"
      transition={{ duration: 0.3, ease: [0.25, 0.46, 0.45, 0.94] }}
    >
      {children}
    </motion.div>
  );
}
