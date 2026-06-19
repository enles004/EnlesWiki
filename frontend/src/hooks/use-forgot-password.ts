import { useMutation } from "@tanstack/react-query";
import { toast } from "sonner";
import { internalApi } from "@/libs/api/internal-client";
import { internalEndpoints } from "@/libs/api/internal-endpoint";
import { ApiResponse } from "@/types/common.types";

interface UseForgotPasswordProps {
      onEmailSuccess: () => void;
      onOtpSuccess: (resetToken: string) => void;
      onPasswordSuccess: () => void;
}

export function useForgotPassword({ onEmailSuccess, onOtpSuccess, onPasswordSuccess }: UseForgotPasswordProps) {
      const forgotPasswordMutation = useMutation({
            mutationFn: async (email: string) => {
                  const res = await internalApi.post<ApiResponse<boolean>>(
                        internalEndpoints.auth.forgotPassword,
                        { email }
                  );
                  return res.data;
            },
            onSuccess: () => {
                  toast.success("OTP sent to your email");
                  onEmailSuccess();
            },
            onError: (error: any) => {
                  toast.error(error.response?.data?.message || "Failed to send OTP");
            },
      });

      const verifyOtpMutation = useMutation({
            mutationFn: async ({ email, otp }: { email: string; otp: string }) => {
                  const res = await internalApi.post<ApiResponse<{ reset_token: string }>>(
                        internalEndpoints.auth.verifyOtp,
                        { email, otp }
                  );
                  return res.data;
            },
            onSuccess: (data) => {
                  if (data.data) {
                        onOtpSuccess(data.data.reset_token);
                  }
            },
            onError: (error: any) => {
                  toast.error(error.response?.data?.message || "Invalid OTP");
            },
      });

      const resetPasswordMutation = useMutation({
            mutationFn: async ({ token, newPassword }: { token: string; newPassword: string }) => {
                  const res = await internalApi.post<ApiResponse<boolean>>(
                        internalEndpoints.auth.resetPassword,
                        { token, new_password: newPassword }
                  );
                  return res.data;
            },
            onSuccess: () => {
                  toast.success("Password reset successfully");
                  onPasswordSuccess();
            },
            onError: (error: any) => {
                  toast.error(error.response?.data?.message || "Failed to reset password");
            },
      });

      return {
            forgotPassword: forgotPasswordMutation,
            verifyOtp: verifyOtpMutation,
            resetPassword: resetPasswordMutation,
      };
}
