import { useCallback, useEffect, useRef, useState } from 'react';

import { refreshAccessToken } from '@/api/client';
import { loadTokens } from '@/api/storage';
import type { ChatMessage, ChatSocketEvent } from '@/api/types';
import { chatSocketUrl } from '@/lib/config';

// Server ishtirokchi bo'lmagan / token yaroqsiz ulanishni shu kod bilan yopadi.
const WS_CLOSE_UNAUTHORIZED = 4401;
// 4401 dan keyin token'ni ketma-ket necha marta refresh qilib ko'ramiz
// (cheksiz loopни oldini olish uchun cheklangan).
const MAX_AUTH_REFRESH_ATTEMPTS = 1;

export type SocketStatus = 'connecting' | 'open' | 'closed';

/**
 * WebSocket'dan kelgan xom (string) ma'lumotni kontrakt hodisasiga aylantiradi.
 * Sof funksiya — birlik testlari uchun alohida eksport qilinadi.
 */
export function parseSocketData(raw: unknown): ChatSocketEvent | null {
  if (typeof raw !== 'string') return null;
  let parsed: unknown;
  try {
    parsed = JSON.parse(raw);
  } catch {
    return null;
  }
  if (!parsed || typeof parsed !== 'object') return null;
  const obj = parsed as Record<string, unknown>;
  if (obj.type === 'message' && obj.message && typeof obj.message === 'object') {
    return { type: 'message', message: obj.message as ChatMessage };
  }
  if (obj.type === 'read' && typeof obj.by === 'string') {
    return { type: 'read', by: obj.by };
  }
  return null;
}

interface UseChatSocketOptions {
  roomId: string;
  enabled?: boolean;
  onMessage?: (message: ChatMessage) => void;
  onRead?: (by: string) => void;
}

interface UseChatSocketResult {
  status: SocketStatus;
  /** Matnli xabar yuboradi; ulanish ochiq bo'lmasa `false` qaytaradi. */
  sendMessage: (text: string) => boolean;
}

// Qayta-ulanish kechikishi (ms) — eksponensial, cheklangan.
const RECONNECT_BASE_MS = 1_000;
const RECONNECT_MAX_MS = 15_000;

/**
 * Chat xonasiga WebSocket ulanishini boshqaradi: token'ni SecureStore'dan oladi,
 * uzilishda avtomatik qayta ulanadi, kelgan hodisalarni callback'larga uzatadi.
 */
export function useChatSocket({
  roomId,
  enabled = true,
  onMessage,
  onRead,
}: UseChatSocketOptions): UseChatSocketResult {
  const [status, setStatus] = useState<SocketStatus>('closed');
  const socketRef = useRef<WebSocket | null>(null);
  const reconnectRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const attemptRef = useRef(0);
  const authRefreshRef = useRef(0);
  const closedByUsRef = useRef(false);

  // Callback'larni ref'da saqlaymiz — ulanishni har renderdan qayta qurmaslik uchun.
  const handlersRef = useRef({ onMessage, onRead });
  handlersRef.current = { onMessage, onRead };

  const connect = useCallback(async () => {
    if (!enabled || !roomId) return;
    const tokens = await loadTokens();
    if (!tokens?.access) {
      setStatus('closed');
      return;
    }
    if (closedByUsRef.current) return;

    setStatus('connecting');
    const socket = new WebSocket(chatSocketUrl(roomId, tokens.access));
    socketRef.current = socket;

    socket.onopen = () => {
      attemptRef.current = 0;
      authRefreshRef.current = 0; // muvaffaqiyatli ulanish — auth hisoblagichni tiklaymiz.
      setStatus('open');
    };

    socket.onmessage = (event: WebSocketMessageEvent) => {
      // Faqat joriy (eng oxirgi) socket'ning xabarlarini qabul qilamiz —
      // orphan (eski) socket qolib ketgan bo'lsa e'tibor bermaymiz.
      if (socketRef.current !== socket) return;
      const parsed = parseSocketData(event.data);
      if (!parsed) return;
      if (parsed.type === 'message') handlersRef.current.onMessage?.(parsed.message);
      else if (parsed.type === 'read') handlersRef.current.onRead?.(parsed.by);
    };

    socket.onclose = (event: WebSocketCloseEvent) => {
      // Orphan socket (bu endi joriy ulanish emas) yopilsa — e'tibor bermaymiz.
      if (socketRef.current !== socket) return;
      setStatus('closed');
      if (closedByUsRef.current) return;

      // 4401 → token eskirgan bo'lishi mumkin. Cheklangan urinishda refresh
      // qilib, YANGI token bilan qayta ulanamiz. Refresh muvaffaqiyatsiz bo'lsa
      // (yoki urinishlar tugasa) — to'xtaymiz, cheksiz loop bo'lmaydi.
      if (event.code === WS_CLOSE_UNAUTHORIZED) {
        if (authRefreshRef.current >= MAX_AUTH_REFRESH_ATTEMPTS) return;
        authRefreshRef.current += 1;
        void (async () => {
          const newAccess = await refreshAccessToken();
          if (!newAccess || closedByUsRef.current) return; // refresh fail → to'xta
          void connect(); // connect() yangilangan token'ni storage'dan o'qiydi.
        })();
        return;
      }

      // Oddiy uzilish — eksponensial kechikish bilan qayta ulanamiz.
      const delay = Math.min(RECONNECT_BASE_MS * 2 ** attemptRef.current, RECONNECT_MAX_MS);
      attemptRef.current += 1;
      reconnectRef.current = setTimeout(() => {
        void connect();
      }, delay);
    };

    socket.onerror = () => {
      socket.close();
    };
  }, [enabled, roomId]);

  useEffect(() => {
    closedByUsRef.current = false;
    void connect();
    return () => {
      closedByUsRef.current = true;
      if (reconnectRef.current) clearTimeout(reconnectRef.current);
      socketRef.current?.close();
      socketRef.current = null;
    };
  }, [connect]);

  const sendMessage = useCallback((text: string): boolean => {
    const socket = socketRef.current;
    const value = text.trim();
    if (!value || !socket || socket.readyState !== WebSocket.OPEN) return false;
    socket.send(JSON.stringify({ text: value }));
    return true;
  }, []);

  return { status, sendMessage };
}
