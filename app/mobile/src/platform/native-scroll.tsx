import { createContext } from 'react';

/** Shared source interface: Android ScrollView and miniapp page scroll implement it. */
export type PageScrollSource = {
  onScroll(top: number): void;
  restore?: { sequence: number; top: number };
  canRestore(): boolean;
  onRestored(sequence: number): void;
};
export const NativeScrollContext = createContext<PageScrollSource | undefined>(undefined);
