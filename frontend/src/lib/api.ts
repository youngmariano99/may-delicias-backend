import {
  ApiError,
  CATALOGO_ERRORES_MD,
  esCodigoErrorMD,
  mapearStatusACodigoMD,
} from "@/lib/errors";
import { obtenerAccessToken, obtenerSupabaseClient } from "@/lib/supabase";

const DEFAULT_API_URL = "http://localhost:8000";
const DEFAULT_TIMEOUT_MS = 10_000;

export type HttpMethod = "GET" | "POST" | "PUT" | "PATCH" | "DELETE";

export interface ApiRequestOptions {
  method?: HttpMethod;
  body?: unknown;
  headers?: Record<string, string>;
  signal?: AbortSignal;
  timeoutMs?: number;
}

export interface HealthResponse {
  status: "ok";
  database: "connected";
  app_env: string;
}

interface BackendErrorEnvelope {
  error?: {
    codigo?: unknown;
    mensaje?: unknown;
    request_id?: unknown;
  };
}

export function obtenerApiBaseUrl(): string {
  const raw = process.env.NEXT_PUBLIC_API_URL?.trim();
  const base = raw && raw.length > 0 ? raw : DEFAULT_API_URL;
  return base.replace(/\/+$/, "");
}

function construirUrl(ruta: string): string {
  const pathNormalizado = ruta.startsWith("/") ? ruta : `/${ruta}`;
  return `${obtenerApiBaseUrl()}${pathNormalizado}`;
}

function combinarSignals(
  externalSignal: AbortSignal | undefined,
  timeoutMs: number
): { signal: AbortSignal; limpiar: () => void } {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  const onExternalAbort = () => controller.abort();
  if (externalSignal) {
    if (externalSignal.aborted) {
      controller.abort();
    } else {
      externalSignal.addEventListener("abort", onExternalAbort, { once: true });
    }
  }

  return {
    signal: controller.signal,
    limpiar: () => {
      clearTimeout(timer);
      externalSignal?.removeEventListener("abort", onExternalAbort);
    },
  };
}

async function parsearJsonSeguro(response: Response): Promise<unknown> {
  const contentType = response.headers.get("content-type") ?? "";
  if (!contentType.includes("application/json")) {
    return null;
  }
  try {
    return (await response.json()) as unknown;
  } catch {
    return null;
  }
}

function construirApiErrorDesdeRespuesta(
  status: number,
  payload: unknown,
  headerRequestId: string | null
): ApiError {
  const envelope =
    payload !== null && typeof payload === "object"
      ? (payload as BackendErrorEnvelope)
      : null;

  const codigoCrudo = envelope?.error?.codigo;
  const mensajeCrudo = envelope?.error?.mensaje;
  const requestIdCrudo = envelope?.error?.request_id;

  const requestId =
    typeof requestIdCrudo === "string" && requestIdCrudo.trim().length > 0
      ? requestIdCrudo.trim()
      : headerRequestId;

  if (esCodigoErrorMD(codigoCrudo)) {
    const mensaje =
      typeof mensajeCrudo === "string" && mensajeCrudo.trim().length > 0
        ? mensajeCrudo.trim()
        : CATALOGO_ERRORES_MD[codigoCrudo];

    return new ApiError({
      codigo: codigoCrudo,
      mensaje,
      status,
      requestId,
    });
  }

  // Fallback OWASP: nunca exponer payloads técnicos no catalogados
  const codigoFallback = mapearStatusACodigoMD(status);
  return new ApiError({
    codigo: codigoFallback,
    mensaje: CATALOGO_ERRORES_MD[codigoFallback],
    status,
    requestId,
  });
}

/**
 * Cliente HTTP tipado hacia FastAPI con manejo centralizado de errores MD-XXXX-NNN.
 */
export async function apiRequest<T>(
  ruta: string,
  opciones: ApiRequestOptions = {}
): Promise<T> {
  const {
    method = "GET",
    body,
    headers = {},
    signal: externalSignal,
    timeoutMs = DEFAULT_TIMEOUT_MS,
  } = opciones;

  const requestHeaders: Record<string, string> = {
    Accept: "application/json",
    ...headers,
  };

  if (!requestHeaders.Authorization && !ruta.startsWith("/health")) {
    const token = await obtenerAccessToken();
    if (token) {
      requestHeaders.Authorization = `Bearer ${token}`;
    }
  }

  let serializedBody: string | undefined;
  if (body !== undefined) {
    requestHeaders["Content-Type"] = "application/json";
    serializedBody = JSON.stringify(body);
  }

  const { signal, limpiar } = combinarSignals(externalSignal, timeoutMs);

  let response: Response;
  try {
    response = await fetch(construirUrl(ruta), {
      method,
      headers: requestHeaders,
      body: serializedBody,
      cache: "no-store",
      signal,
    });
  } catch {
    limpiar();
    throw new ApiError({
      codigo: "MD-CORE-002",
      mensaje: CATALOGO_ERRORES_MD["MD-CORE-002"],
      status: 503,
      requestId: null,
    });
  } finally {
    limpiar();
  }

  const headerRequestId = response.headers.get("X-Request-ID");

  if (!response.ok) {
    if (response.status === 401) {
      const supabase = obtenerSupabaseClient();
      if (supabase) {
        void supabase.auth.signOut();
      }
    }
    const errorPayload = await parsearJsonSeguro(response);
    throw construirApiErrorDesdeRespuesta(response.status, errorPayload, headerRequestId);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  const data = await parsearJsonSeguro(response);
  return data as T;
}

export function apiGet<T>(
  ruta: string,
  opciones?: Omit<ApiRequestOptions, "method" | "body">
): Promise<T> {
  return apiRequest<T>(ruta, { ...opciones, method: "GET" });
}

export function apiPost<T>(
  ruta: string,
  body: unknown,
  opciones?: Omit<ApiRequestOptions, "method" | "body">
): Promise<T> {
  return apiRequest<T>(ruta, { ...opciones, method: "POST", body });
}

export function apiPatch<T>(
  ruta: string,
  body: unknown,
  opciones?: Omit<ApiRequestOptions, "method" | "body">
): Promise<T> {
  return apiRequest<T>(ruta, { ...opciones, method: "PATCH", body });
}

export function apiPut<T>(
  ruta: string,
  body: unknown,
  opciones?: Omit<ApiRequestOptions, "method" | "body">
): Promise<T> {
  return apiRequest<T>(ruta, { ...opciones, method: "PUT", body });
}

export function apiDelete<T = void>(
  ruta: string,
  opciones?: Omit<ApiRequestOptions, "method" | "body">
): Promise<T> {
  return apiRequest<T>(ruta, { ...opciones, method: "DELETE" });
}

/**
 * Verifica conectividad real con FastAPI y PostgreSQL (GET /health).
 */
export function verificarSaludApi(signal?: AbortSignal): Promise<HealthResponse> {
  return apiGet<HealthResponse>("/health", { signal, timeoutMs: 5_000 });
}

export { ApiError, normalizarErrorCliente } from "@/lib/errors";
export type { CodigoErrorMD, ErrorAmigable } from "@/lib/errors";
