import { BookOpen, FolderGit, Network, Search } from "lucide-react";

export const SIDEBAR_CONFIG = {
  navMain: [
    {
      title: "Repositories",
      url: "/repositories",
      icon: FolderGit,
    },
    {
      title: "Ask Enles",
      url: "/search",
      icon: Search,
      requiresRepo: true,
    },
    {
      title: "Code Wiki",
      url: "/wiki",
      icon: BookOpen,
      requiresRepo: true,
    },
    {
      title: "Code Graph",
      url: "/graph",
      icon: Network,
      requiresRepo: true,
    },
  ],
};
