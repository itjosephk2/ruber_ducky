"use client";

import { useCallback, useEffect, useState } from "react";

import { errorMessage } from "./api";

// Load something for a page (a subject, a module), tagged with the id it's for, so after
// moving to another page the old one's data is ignored until the new one arrives.
// `reload` fetches again after a change, without blanking the page.
export function useResource<T>(id: string, load: (id: string) => Promise<T>) {
  const [loaded, setLoaded] = useState<{ id: string; data?: T; error?: string } | null>(null);

  const reload = useCallback(async () => {
    try {
      const data = await load(id);
      setLoaded({ id, data });
    } catch (e) {
      setLoaded({ id, error: errorMessage(e) });
    }
  }, [id, load]);

  useEffect(() => {
    let cancelled = false; // ignore a slow response if the user has already moved on
    load(id)
      .then((data) => !cancelled && setLoaded({ id, data }))
      .catch((e) => !cancelled && setLoaded({ id, error: errorMessage(e) }));
    return () => {
      cancelled = true;
    };
  }, [id, load]);

  const current = loaded?.id === id ? loaded : null;
  return { data: current?.data, error: current?.error, reload };
}
