import { Suspense } from "react";
import { GraphPageContent } from "@/components/atomics/organisms/feature/graph/graph-page-content";
import { Spinner } from "@/components/ui/spinner";

export const dynamic = 'force-dynamic';

export default async function GraphRoutePage({
  searchParams,
}: {
  searchParams: Promise<{ repo?: string; node?: string; view?: string }>;
}) {
  void await searchParams;

  return (
    <Suspense fallback={<div className="flex items-center justify-center h-full"><Spinner className="size-8" /></div>}>
      <GraphPageContent />
    </Suspense>
  );
}
