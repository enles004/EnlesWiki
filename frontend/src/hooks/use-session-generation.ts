import { useRef } from "react";

export function useSessionGeneration() {
  const generation = useRef(0);

  const bump = () => {
    generation.current += 1;
    return generation.current;
  };

  const isCurrent = (gen: number) => gen === generation.current;

  return { bump, isCurrent };
}
