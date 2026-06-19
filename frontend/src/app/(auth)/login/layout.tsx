import LoginLayout from "@/components/atomics/templates/layout/LoginLayout";

export default function LoginMainLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return <LoginLayout>{children}</LoginLayout>;
}
