import { Suspense } from "react";
import RepositoriesForm from "@/components/atomics/organisms/feature/repositories/repository-form";
import { Spinner } from "@/components/ui/spinner";

export const dynamic = 'force-dynamic';

export default function RepositoryPage() {
    return (
        <Suspense fallback={<div className="flex items-center justify-center h-full py-20"><Spinner className="size-8" /></div>}>
            <RepositoriesForm />
        </Suspense>
    );
}