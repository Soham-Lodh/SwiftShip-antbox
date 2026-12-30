import { useCallback, useEffect, useRef } from "react";

/** Shared cancellation primitive for page-level network work. */
export function useAbortableTask() {
  const controller = useRef();
  useEffect(() => () => controller.current?.abort(), []);
  return useCallback(async (task) => {
    controller.current?.abort();
    const next = new AbortController();
    controller.current = next;
    try {
      return await task(next.signal);
    } finally {
      if (controller.current === next) controller.current = null;
    }
  }, []);
}
