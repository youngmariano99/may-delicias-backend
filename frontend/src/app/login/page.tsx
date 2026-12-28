"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { Lock } from "lucide-react";
import { ErrorBanner } from "@/components/ErrorBanner";
import { CATALOGO_ERRORES_MD, type ErrorAmigable } from "@/lib/errors";
import { obtenerSupabaseClient } from "@/lib/supabase";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [ingresando, setIngresando] = useState(false);
  const [error, setError] = useState<ErrorAmigable | null>(null);

  async function manejarLogin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);

    const supabase = obtenerSupabaseClient();
    if (!supabase) {
      router.replace("/");
      return;
    }

    if (!email.trim() || !password) {
      setError({
        codigo: "MD-AUTH-001",
        mensaje: CATALOGO_ERRORES_MD["MD-AUTH-001"],
        requestId: null,
      });
      return;
    }

    setIngresando(true);
    try {
      const { error: authError } = await supabase.auth.signInWithPassword({
        email: email.trim(),
        password,
      });

      if (authError) {
        setError({
          codigo: "MD-AUTH-001",
          mensaje: CATALOGO_ERRORES_MD["MD-AUTH-001"],
          requestId: null,
        });
        setIngresando(false);
        return;
      }

      router.replace("/");
    } catch {
      setError({
        codigo: "MD-CORE-002",
        mensaje: CATALOGO_ERRORES_MD["MD-CORE-002"],
        requestId: null,
      });
      setIngresando(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-canvas px-4 py-10 text-ink">
      <div className="w-full max-w-sm space-y-6 border border-border-strong bg-surface p-6 sm:p-8">
        <header className="space-y-2 border-b border-border pb-5">
          <p className="font-mono text-[11px] font-semibold uppercase tracking-[0.18em] text-accent">
            Acceso Privado
          </p>
          <h1 className="text-2xl font-semibold tracking-tight text-ink">
            May Delicias
          </h1>
          <p className="text-xs leading-relaxed text-ink-secondary">
            Ingresá con tu correo y contraseña autorizados para operar el sistema.
          </p>
        </header>

        {error ? <ErrorBanner error={error} onDismiss={() => setError(null)} /> : null}

        <form onSubmit={(event) => void manejarLogin(event)} noValidate className="space-y-4">
          <div className="space-y-1.5">
            <label
              htmlFor="login-email"
              className="block text-xs font-semibold uppercase tracking-wider text-ink-secondary"
            >
              Correo electrónico
            </label>
            <input
              id="login-email"
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              disabled={ingresando}
              placeholder="tu-email@ejemplo.com"
              className="w-full border border-border-strong bg-canvas px-3 py-2.5 text-sm text-ink placeholder:text-ink-muted focus:border-accent"
            />
          </div>

          <div className="space-y-1.5">
            <label
              htmlFor="login-password"
              className="block text-xs font-semibold uppercase tracking-wider text-ink-secondary"
            >
              Contraseña
            </label>
            <input
              id="login-password"
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              disabled={ingresando}
              placeholder="••••••••"
              className="w-full border border-border-strong bg-canvas px-3 py-2.5 text-sm text-ink placeholder:text-ink-muted focus:border-accent"
            />
          </div>

          <button
            type="submit"
            disabled={ingresando}
            className="inline-flex w-full items-center justify-center gap-2 bg-accent px-4 py-3 text-xs font-semibold uppercase tracking-wider text-accent-ink transition-colors hover:bg-accent-hover disabled:opacity-60"
          >
            <Lock className="h-3.5 w-3.5" aria-hidden="true" />
            {ingresando ? "Ingresando..." : "Ingresar"}
          </button>
        </form>
      </div>
    </div>
  );
}
