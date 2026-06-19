"use client";

import AdminLayout from "@/components/atomics/templates/layout/AdminLayout";
import { AdminGuard } from "@/components/atomics/organisms/guards/admin-guard";

export default function Layout({ children }: { children: React.ReactNode }) {
      return (
            <AdminGuard>
                  <AdminLayout>{children}</AdminLayout>
            </AdminGuard>
      );
}
