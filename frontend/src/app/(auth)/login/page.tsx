import { Suspense } from "react";
import { LoginForm } from "@/components/atomics/organisms/feature/login-form";
import { Spinner } from "@/components/ui/spinner";

export default function LoginPage() {
  return (
    <Suspense fallback={<div className="flex items-center justify-center h-screen"><Spinner className="size-8" /></div>}>
      <LoginForm />
    </Suspense>
  );
}
