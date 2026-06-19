const routeMap: Record<string, string> = {
  "/dashboard": "breadcrumb.dashboard",
  "/repositories": "breadcrumb.repositories",
  "/search": "breadcrumb.askEnles",
  "/wiki": "breadcrumb.wiki",
  "/graph": "breadcrumb.graph",
  "/admin/dashboard": "admin.sidebar.dashboard",
  "/admin/users": "admin.sidebar.users",
  "/admin/repositories": "admin.sidebar.repositories",
  "/admin/llm-usage": "admin.sidebar.llmManagement",
  "/admin/chat-feedback": "admin.sidebar.chatFeedback",
  "/admin/notifications": "admin.sidebar.notifications",
  "/admin/audit-log": "admin.sidebar.auditLog",
};

export type BreadcrumbItem = {
  labelKey: string;
  href: string;
};

export function generateBreadcrumbs(pathname: string): BreadcrumbItem[] {
  const segments = pathname.split("/").filter(Boolean);
  const breadcrumbs: BreadcrumbItem[] = [];

  if (segments.length === 0) {
    return [{ labelKey: "breadcrumb.dashboard", href: "/dashboard" }];
  }

  let currentPath = "";
  segments.forEach((segment, index) => {
    currentPath += `/${segment}`;

    const labelKey =
      routeMap[currentPath] ||
      segment.charAt(0).toUpperCase() + segment.slice(1).replace(/-/g, " ");
    breadcrumbs.push({
      labelKey,
      href: currentPath,
    });
  });

  return breadcrumbs;
}
