import AuthenticatedLayout from "@/components/atomics/templates/layout/AuthenticatedLayout";
import { Toaster } from "sonner";

export default function CodebaseLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <AuthenticatedLayout>
      {children}
    </AuthenticatedLayout>
  );
}
