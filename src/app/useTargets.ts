import { useOutletContext } from "react-router";
import type { Targets } from "../domain/types";

export const useTargets = () => useOutletContext<{ targets: Targets[] }>().targets;
