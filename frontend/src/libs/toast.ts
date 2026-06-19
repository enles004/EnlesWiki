import { toast } from "sonner";

export const showSuccess = (message: string, description?: string) =>
  toast.success(message, description ? { description } : undefined);

export const showWarning = (message: string, description?: string) =>
  toast.warning(message, description ? { description } : undefined);

export const showError = (message: string, description?: string) =>
  toast.error(message, description ? { description } : undefined);

export const showInfo = (message: string, description?: string) =>
  toast.message(message, description ? { description } : undefined);

export const showPromise = <T>(
  p: Promise<T>,
  messages: { loading: string; success: string; error: string },
) =>
  toast.promise(p, {
    loading: messages.loading,
    success: messages.success,
    error: messages.error,
  });
