import { Suspense } from "react";
import { SearchPageContent } from "@/components/atomics/organisms/feature/search/search-page-content";
import { Spinner } from "@/components/ui/spinner";

export const dynamic = 'force-dynamic';

export default async function SearchPage() {
  return (
    <Suspense fallback={<div className="flex items-center justify-center h-full py-20"><Spinner className="size-8" /></div>}>
      <SearchPageContent />
    </Suspense>
  );
}
