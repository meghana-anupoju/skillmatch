import { describe, expect, it } from "vitest";
import { formatSeconds, parseServerDate, scoreTone, timeAgo, waitText } from "./util";

describe("util", () => {
  it("formats a countdown", () => {
    expect(formatSeconds(600)).toBe("10:00");
    expect(formatSeconds(65.9)).toBe("1:05");
    expect(formatSeconds(-5)).toBe("0:00");
  });
  it("chooses a colour band for a score", () => {
    expect([0, 39, 40, 69, 70, 100].map(scoreTone)).toEqual(["low", "low", "mid", "mid", "high", "high"]);
  });
  it("runs in a non-UTC timezone, so UTC/local mix-ups are visible", () => {
    expect(new Date("2026-12-07T10:00:00Z").getHours()).toBe(15);   // India: UTC+5:30
  });
  it("reads server times as UTC even when the timezone suffix is missing", () => {
    expect(parseServerDate("2026-12-07T10:00:00").toISOString()).toBe("2026-12-07T10:00:00.000Z");
    expect(parseServerDate("2026-12-07T10:00:00Z").toISOString()).toBe("2026-12-07T10:00:00.000Z");
    expect(parseServerDate("2026-12-07T15:30:00+05:30").toISOString()).toBe("2026-12-07T10:00:00.000Z");
  });
  it("describes waiting and elapsed time", () => {
    expect(waitText(86400)).toBe("24 h 0 min");
    expect(waitText(90)).toBe("2 min");
    expect(waitText(5)).toBe("1 min");
    expect(timeAgo(0, 30_000)).toBe("just now");
    expect(timeAgo(0, 3 * 3600_000)).toBe("3 h ago");
  });
});
