
import {
      AlertDialog,
      AlertDialogAction,
      AlertDialogCancel,
      AlertDialogContent,
      AlertDialogDescription,
      AlertDialogFooter,
      AlertDialogHeader,
      AlertDialogTitle,
} from "@/components/ui/alert-dialog";

interface UserActionConfirmDialogProps {
      open: boolean;
      onOpenChange: (open: boolean) => void;
      title: string;
      description: React.ReactNode;
      actionLabel?: string;
      cancelLabel?: string;
      variant?: "default" | "destructive";
      onConfirm: () => void;
      isLoading?: boolean;
}

export function UserActionConfirmDialog({
      open,
      onOpenChange,
      title,
      description,
      actionLabel = "Continue",
      cancelLabel = "Cancel",
      variant = "default",
      onConfirm,
      isLoading = false,
}: UserActionConfirmDialogProps) {
      return (
            <AlertDialog open={open} onOpenChange={onOpenChange}>
                  <AlertDialogContent>
                        <AlertDialogHeader>
                              <AlertDialogTitle>{title}</AlertDialogTitle>
                              <AlertDialogDescription>
                                    {description}
                              </AlertDialogDescription>
                        </AlertDialogHeader>
                        <AlertDialogFooter>
                              <AlertDialogCancel disabled={isLoading}>{cancelLabel}</AlertDialogCancel>
                              <AlertDialogAction
                                    onClick={(e) => {
                                          e.preventDefault();
                                          onConfirm();
                                    }}
                                    disabled={isLoading}
                                    className={variant === "destructive" ? "bg-red-500 hover:bg-red-600 focus:ring-red-500" : ""}
                              >
                                    {isLoading ? "Processing..." : actionLabel}
                              </AlertDialogAction>
                        </AlertDialogFooter>
                  </AlertDialogContent>
            </AlertDialog>
      );
}
