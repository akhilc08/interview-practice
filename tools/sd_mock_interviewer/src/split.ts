export const CHAT_MIN_PX = 260;
export const BOARD_MIN_PX = 360;
export const DEFAULT_BOARD_FRACTION = 0.7;

/** Given the chat panel's desired width, returns the board's share of the total width. */
export function clampSplit(chatPx: number, totalPx: number): number {
  if (totalPx < CHAT_MIN_PX + BOARD_MIN_PX) return DEFAULT_BOARD_FRACTION;
  const chat = Math.min(Math.max(chatPx, CHAT_MIN_PX), totalPx - BOARD_MIN_PX);
  return 1 - chat / totalPx;
}
