"use client";

import * as React from "react";
import { AdminSidebar } from "@/components/atomics/organisms/layout/admin-sidebar";
import {
  Breadcrumb,
  BreadcrumbItem,
  BreadcrumbLink,
  BreadcrumbList,
  BreadcrumbPage,
  BreadcrumbSeparator,
} from "@/components/ui/breadcrumb";
import { Separator } from "@/components/ui/separator";
import {
  SidebarInset,
  SidebarProvider,
  SidebarTrigger,
} from "@/components/ui/sidebar";
import { usePathname } from "next/navigation";
import { useMemo } from "react";
import { generateBreadcrumbs } from "@/libs/breadcrumb-utils";
import { useTranslation } from "@/i18n/use-translation";

export default function AdminLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const pathname = usePathname();
  const breadcrumbs = useMemo(() => generateBreadcrumbs(pathname), [pathname]);
  const { t } = useTranslation();

  return (
    <SidebarProvider>
      <AdminSidebar />

      <SidebarInset className="!bg-transparent w-full overflow-x-hidden h-screen flex flex-col">
        {/* Top header matching sidebar-10 clean style */}
        <header className="flex h-14 shrink-0 items-center gap-2 px-4 w-full bg-background/60 backdrop-blur-xl border-b border-border">
          <SidebarTrigger className="-ml-1 cursor-pointer text-muted-foreground hover:text-foreground hover:bg-accent rounded-lg transition-all duration-200" />
          <Separator
            orientation="vertical"
            className="mr-2 data-[orientation=vertical]:h-4 bg-border"
          />
          <Breadcrumb>
            <BreadcrumbList>
              {breadcrumbs.map((crumb, index) => {
                const isLast = index === breadcrumbs.length - 1;
                return (
                  <React.Fragment key={crumb.href}>
                    <BreadcrumbItem className="hidden md:block">
                      {isLast ? (
                        <BreadcrumbPage className="text-foreground font-medium">
                          {t(crumb.labelKey)}
                        </BreadcrumbPage>
                      ) : (
                        <BreadcrumbLink
                          href={crumb.href}
                          className="text-muted-foreground hover:text-foreground transition-colors"
                        >
                          {t(crumb.labelKey)}
                        </BreadcrumbLink>
                      )}
                    </BreadcrumbItem>
                    {!isLast && (
                      <BreadcrumbSeparator className="hidden md:block text-muted-foreground/50" />
                    )}
                  </React.Fragment>
                );
              })}
            </BreadcrumbList>
          </Breadcrumb>
        </header>

        {/* Main content area */}
        <main className="flex-1 min-h-0 overflow-y-auto flex flex-col relative">
          {/* Content */}
          <div className="flex-1 min-h-0 flex flex-col p-3 sm:p-6 gap-6">
            {children}
          </div>
        </main>
      </SidebarInset>
    </SidebarProvider>
  );
}
