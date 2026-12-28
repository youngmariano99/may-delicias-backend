import { createClient, type SupabaseClient } from "@supabase/supabase-js";

let clienteCacheado: SupabaseClient | null = null;

function leerConfigSupabase(): { url: string; key: string } | null {
  const url = process.env.NEXT_PUBLIC_SUPABASE_URL?.trim();
  const key = process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY?.trim();
  if (!url || !key) return null;
  return { url, key };
}

/**
 * Indica si la autenticación con Supabase Auth está habilitada en este entorno.
 */
export function supabaseAuthHabilitado(): boolean {
  return leerConfigSupabase() !== null;
}

/**
 * Devuelve el cliente singleton de Supabase en navegador usando exclusivamente la clave publishable.
 */
export function obtenerSupabaseClient(): SupabaseClient | null {
  const config = leerConfigSupabase();
  if (!config) return null;

  if (!clienteCacheado) {
    clienteCacheado = createClient(config.url, config.key, {
      auth: {
        persistSession: true,
        autoRefreshToken: true,
        detectSessionInUrl: false,
      },
    });
  }
  return clienteCacheado;
}

/**
 * Obtiene el JWT vigente del usuario autenticado para enviarlo como Bearer a FastAPI.
 */
export async function obtenerAccessToken(): Promise<string | null> {
  const supabase = obtenerSupabaseClient();
  if (!supabase) return null;
  const { data } = await supabase.auth.getSession();
  return data.session?.access_token ?? null;
}
