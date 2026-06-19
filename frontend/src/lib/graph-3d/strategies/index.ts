import type { GraphViewMode } from "@/types/graph.types";
import type { Graph3DStrategy } from "./types";
import { galaxyStrategy } from "./galaxy-strategy";
import { hierarchyStrategy } from "./hierarchy-strategy";
import { flowStrategy } from "./flow-strategy";
import { localStrategy } from "./local-strategy";

export * from "./types";

export function createStrategy(viewMode: GraphViewMode): Graph3DStrategy {
  switch (viewMode) {
    case "tree":
      return hierarchyStrategy;
    case "dependency":
      return flowStrategy;
    case "explorer":
      return localStrategy;
    case "force":
    default:
      return galaxyStrategy;
  }
}
