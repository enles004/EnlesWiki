'use client'
import { useMemo } from "react";
import { Bird } from "lucide-react";
import Snowfall from "react-snowfall";
import { usePathname } from "next/navigation";

const SEASON_CONFIG = {
  spring: {
    color: "#f9a8d4",
    count: 50,
    radius: [1.5, 3.5],
    wind: [-0.5, 1],
    speed: [0.5, 1.8],
  },
  summer: {
    color: "#4ade80",
    count: 50,
    radius: [1.5, 3.5],
    wind: [-0.3, 0.5],
    speed: [0.4, 1.2],
  },
  autumn: {
    color: "#fb923c",
    count: 50,
    radius: [1.5, 3.5],
    wind: [-0.8, 1.5],
    speed: [0.6, 2],
  },
  winter: {
    color: "#e2e8f0",
    count: 80,
    radius: [1, 4],
    wind: [-0.5, 1],
    speed: [0.5, 2],
  },
};

function getSeason(month: number) {
  if (month >= 0 && month <= 2) return "spring";
  if (month >= 3 && month <= 5) return "summer";
  if (month >= 6 && month <= 8) return "autumn";
  return "winter";
}

export default function LoginLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const pathname = usePathname();
  const isForgotPassword = pathname?.includes("forgot_password");

  const config = useMemo(() => {
    const season = getSeason(new Date().getMonth());
    return SEASON_CONFIG[season];
  }, []);

  return (
      <div className="relative min-h-svh w-full overflow-hidden flex flex-col justify-between">


        <Snowfall
          snowflakeCount={config.count}
          radius={config.radius as [number, number]}
          wind={config.wind as [number, number]}
          speed={config.speed as [number, number]}
          color={config.color}
          style={{ position: "fixed", zIndex: 50, pointerEvents: "none" }}
        />
        
        <div className="flex flex-col gap-6 p-6 md:p-10 flex-1 relative z-10">
          {!isForgotPassword && (
            <div className="flex justify-center gap-2 md:justify-start">
              <a href="#" className="flex items-center gap-2.5 font-medium tracking-[0.14em] uppercase text-xs font-mono text-foreground/80 hover:text-foreground transition-colors">
                <div className="flex size-8 items-center justify-center rounded-full bg-primary/10 shrink-0">
                  <Bird className="size-4 text-primary" />
                </div>
                EnlesWiki
              </a>
            </div>
          )}
          <div className="flex flex-1 items-center justify-center py-6">
            <div className="w-full max-w-[420px]">{children}</div>
          </div>
        </div>
      </div>
  );
}
