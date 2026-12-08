import { Platform } from "react-native";
import * as SecureStore from "expo-secure-store";

const CHUNK_SIZE = 1800;

function countKey(key: string): string {
  return `${key}__chunks`;
}

function chunkKey(key: string, index: number): string {
  return `${key}__chunk_${index}`;
}

async function removeNativeChunks(key: string): Promise<void> {
  const rawCount = await SecureStore.getItemAsync(countKey(key));
  const count = rawCount ? Number(rawCount) : 0;
  if (Number.isFinite(count) && count > 0) {
    for (let i = 0; i < count; i += 1) {
      await SecureStore.deleteItemAsync(chunkKey(key, i));
    }
  }
  await SecureStore.deleteItemAsync(countKey(key));
  await SecureStore.deleteItemAsync(key);
}

/**
 * Persistent storage adapter for Supabase sessions.
 * Uses localStorage on Web (when available) and chunked expo-secure-store on iOS/Android
 * so sessions larger than SecureStore's 2048-byte limit persist cleanly.
 */
export const supabaseSessionStorage = {
  async getItem(key: string): Promise<string | null> {
    if (Platform.OS === "web") {
      if (typeof window === "undefined" || !window.localStorage) return null;
      return window.localStorage.getItem(key);
    }

    const rawCount = await SecureStore.getItemAsync(countKey(key));
    if (!rawCount) {
      return SecureStore.getItemAsync(key);
    }

    const count = Number(rawCount);
    if (!Number.isFinite(count) || count <= 0) return null;

    const parts: string[] = [];
    for (let i = 0; i < count; i += 1) {
      const part = await SecureStore.getItemAsync(chunkKey(key, i));
      if (part === null) return null;
      parts.push(part);
    }
    return parts.join("");
  },

  async setItem(key: string, value: string): Promise<void> {
    if (Platform.OS === "web") {
      if (typeof window === "undefined" || !window.localStorage) return;
      window.localStorage.setItem(key, value);
      return;
    }

    await removeNativeChunks(key);

    if (value.length <= CHUNK_SIZE) {
      await SecureStore.setItemAsync(key, value);
      return;
    }

    const chunks: string[] = [];
    for (let offset = 0; offset < value.length; offset += CHUNK_SIZE) {
      chunks.push(value.slice(offset, offset + CHUNK_SIZE));
    }

    for (let i = 0; i < chunks.length; i += 1) {
      await SecureStore.setItemAsync(chunkKey(key, i), chunks[i]);
    }
    await SecureStore.setItemAsync(countKey(key), String(chunks.length));
  },

  async removeItem(key: string): Promise<void> {
    if (Platform.OS === "web") {
      if (typeof window === "undefined" || !window.localStorage) return;
      window.localStorage.removeItem(key);
      return;
    }

    await removeNativeChunks(key);
  },
};
