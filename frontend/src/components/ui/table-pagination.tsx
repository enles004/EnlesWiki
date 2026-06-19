import { cn } from '@/libs/utils';
import { Button } from '@/components/ui/button';
import {
  ChevronLeft,
  ChevronRight,
  ChevronsLeft,
  ChevronsRight,
} from 'lucide-react';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Label } from '@/components/ui/label';

interface TablePaginationProps {
  currentPage: number;
  totalPages: number;
  pageSize: number;
  totalItems: number;
  selectedCount?: number; // Supports optional selected rows indicator
  onPageChange: (page: number) => void;
  onPageSizeChange: (pageSize: number) => void;
}

export function TablePagination({
  currentPage,
  totalPages,
  pageSize,
  totalItems,
  selectedCount,
  onPageChange,
  onPageSizeChange,
}: TablePaginationProps) {
  const safeTotalPages = totalPages || 1;
  const hasPrevious = currentPage > 1;
  const hasNext = currentPage < safeTotalPages;

  return (
    <div className="w-full flex flex-col lg:flex-row items-center justify-between gap-4 text-muted-foreground bg-transparent font-mono">
      {/* Left side: Selected indicator or row range indicator */}
      <div className="text-xs font-semibold text-muted-foreground/80 w-full lg:w-auto text-left">
        {selectedCount !== undefined ? (
          <span>
            {selectedCount} of {totalItems} row(s) selected.
          </span>
        ) : (
          <span>
            Showing {(currentPage - 1) * pageSize + 1}-{Math.min(currentPage * pageSize, totalItems)} of {totalItems} entries
          </span>
        )}
      </div>

      {/* Right side: Shadcn style pagination metrics & triggers */}
      <div className="flex flex-col sm:flex-row items-center gap-4 sm:gap-6 ml-auto w-full lg:w-auto justify-between sm:justify-end">
        {/* Rows per page Selector */}
        <div className="flex items-center gap-2">
          <Label htmlFor="rows-per-page" className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground/60">
            Rows per page
          </Label>
          <Select
            value={pageSize.toString()}
            onValueChange={value => onPageSizeChange(Number(value))}
          >
            <SelectTrigger className="h-8 w-20 bg-card/45 border-border/40 hover:bg-muted/30 transition-all rounded-lg text-xs font-bold font-mono" id="rows-per-page">
              <SelectValue />
            </SelectTrigger>
            <SelectContent className="rounded-xl border border-border/40 bg-card/95 backdrop-blur-md">
              {[10, 20, 30, 40, 50].map(size => (
                <SelectItem key={size} value={size.toString()} className="text-xs font-mono font-semibold cursor-pointer">
                  {size}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        {/* Page index metric */}
        <div className="text-xs font-bold text-foreground/85 font-mono tracking-wide">
          Page {currentPage} of {safeTotalPages}
        </div>

        {/* Direction arrows */}
        <div className="flex items-center gap-1.5">
          <Button
            variant="outline"
            className="h-8 w-8 p-0 rounded-lg border-border/40 bg-card/30 hover:bg-muted/40 transition-all cursor-pointer disabled:pointer-events-none disabled:opacity-30"
            onClick={() => onPageChange(1)}
            disabled={!hasPrevious}
          >
            <span className="sr-only">Go to first page</span>
            <ChevronsLeft className="size-4 text-muted-foreground" />
          </Button>
          <Button
            variant="outline"
            className="h-8 w-8 p-0 rounded-lg border-border/40 bg-card/30 hover:bg-muted/40 transition-all cursor-pointer disabled:pointer-events-none disabled:opacity-30"
            onClick={() => onPageChange(currentPage - 1)}
            disabled={!hasPrevious}
          >
            <span className="sr-only">Go to previous page</span>
            <ChevronLeft className="size-4 text-muted-foreground" />
          </Button>
          <Button
            variant="outline"
            className="h-8 w-8 p-0 rounded-lg border-border/40 bg-card/30 hover:bg-muted/40 transition-all cursor-pointer disabled:pointer-events-none disabled:opacity-30"
            onClick={() => onPageChange(currentPage + 1)}
            disabled={!hasNext}
          >
            <span className="sr-only">Go to next page</span>
            <ChevronRight className="size-4 text-muted-foreground" />
          </Button>
          <Button
            variant="outline"
            className="h-8 w-8 p-0 rounded-lg border-border/40 bg-card/30 hover:bg-muted/40 transition-all cursor-pointer disabled:pointer-events-none disabled:opacity-30"
            onClick={() => onPageChange(safeTotalPages)}
            disabled={!hasNext}
          >
            <span className="sr-only">Go to last page</span>
            <ChevronsRight className="size-4 text-muted-foreground" />
          </Button>
        </div>
      </div>
    </div>
  );
}
