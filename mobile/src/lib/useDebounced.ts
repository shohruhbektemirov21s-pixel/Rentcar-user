import { useEffect, useState } from 'react';

/** Qiymatni belgilangan kechikish bilan qaytaradi (qidiruvda ortiqcha so'rovni oldini oladi). */
export function useDebounced<T>(value: T, delayMs = 300): T {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const id = setTimeout(() => setDebounced(value), delayMs);
    return () => clearTimeout(id);
  }, [value, delayMs]);
  return debounced;
}
