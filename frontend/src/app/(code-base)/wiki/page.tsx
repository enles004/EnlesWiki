import { Suspense } from "react";
import WikiPageContent from "./wiki-page-content";

export const dynamic = "force-dynamic";

export default function WikiPage() {
  return (
    <Suspense>
      <WikiPageContent />
    </Suspense>
  );
}
