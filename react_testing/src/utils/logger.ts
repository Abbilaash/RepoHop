/**
 * Tiny structured logger shared across the app.
 *
 * Intentionally a high-fan-in utility hub: most modules import from here,
 * which makes it a good stress test for hub-dampened ranking.
 */
export type LogLevel = "debug" | "info" | "warn" | "error";

const LEVEL_ORDER: Record<LogLevel, number> = {
  debug: 0,
  info: 1,
  warn: 2,
  error: 3,
};

let minLevel: LogLevel = "info";

/** Raise or lower the global minimum log level. */
export function setLogLevel(level: LogLevel): void {
  minLevel = level;
}

/** Emit one log line if the level passes the global threshold. */
export function log(level: LogLevel, scope: string, message: string): void {
  if (LEVEL_ORDER[level] < LEVEL_ORDER[minLevel]) {
    return;
  }
  const line = `[brewhub:${scope}] ${message}`;
  if (level === "error") {
    console.error(line);
  } else if (level === "warn") {
    console.warn(line);
  } else {
    console.log(line);
  }
}

export function logDebug(scope: string, message: string): void {
  log("debug", scope, message);
}

export function logInfo(scope: string, message: string): void {
  log("info", scope, message);
}

export function logWarn(scope: string, message: string): void {
  log("warn", scope, message);
}

export function logError(scope: string, message: string): void {
  log("error", scope, message);
}