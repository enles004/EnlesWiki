import type { Link3D, Node3D } from "../types";
import type { Force } from "../strategies/types";

/**
 * Returns a no-op force used as a marker on the simulation. The actual
 * alpha-drift behavior is configured through the simulation's alphaTarget,
 * not via tick-level forces. This factory exists so strategies can declare
 * "alpha drift is active for this view" symmetrically with other forces.
 */
export function forceAlphaDrift(): Force<Node3D, Link3D> {
  const force: Force<Node3D, Link3D> = function () {
    // intentional no-op: alphaTarget on the simulation handles the drift
  };
  // d3-force expects optional initialize(nodes) — leave undefined.
  return force;
}

export const ALPHA_DRIFT_MIN = 0.012;
export const ALPHA_DRIFT_KICK = 0.3;
