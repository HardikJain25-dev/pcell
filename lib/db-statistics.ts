import { createClient, Client } from "@libsql/client";

let statsDb: Client;

if (process.env.TURSO_STATS_DATABASE_URL && process.env.TURSO_STATS_AUTH_TOKEN) {
  statsDb = createClient({
    url: process.env.TURSO_STATS_DATABASE_URL,
    authToken: process.env.TURSO_STATS_AUTH_TOKEN,
  });
} else {
  // Create a mock client for build time when env vars aren't available
  statsDb = {
    execute: async () => ({ rows: [] }),
    batch: async () => [],
    transaction: async () => ({
      execute: async () => ({ rows: [] }),
      commit: async () => {},
      rollback: async () => {},
      close: async () => {},
    }),
    close: async () => {},
  } as unknown as Client;
}

export { statsDb };
