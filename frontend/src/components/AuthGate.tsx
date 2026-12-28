"use client";

import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { AppShell } from "@/components/AppShell";
import { obtenerSupabaseClient, supabaseAuthHabilitado } from "@/lib/supabase";

interface AuthGateProps {
  children: ReactNode;
}

/**
 * Protege toda la interfaz operativa exigiendo sesión válida de Supabase Auth.
 * En /login renderiza pantalla limpia sin barra de navegación.
 */
export function AuthGate({ children }: AuthGateProps) {
  const pathname = usePathname();
  const router = useRouter();
  const authActiva = supabaseAuthHabilitado();

  const [verificando, setVerificando] = useState(authActiva);
  const [usuarioEmail, setUsuarioEmail] = useState<string | null>(null);

  useEffect(() => {
    if (!authActiva) return;

    const supabase = obtenerSupabaseClient();
    if (!supabase) return;

    let activo = true;

    supabase.auth.getSession().then(({ data }) => {
      if (!activo) return;
      const email = data.session?.user?.email ?? null;
      setUsuarioEmail(email);
      setVerificando(false);

      if (!data.session && pathname !== "/login") {
        router.replace("/login");
      } else if (data.session && pathname === "/login") {
        router.replace("/");
      }
    });

    const { data: listener } = supabase.auth.onAuthStateChange((_evento, session) => {
      if (!activo) return;
      const email = session?.user?.email ?? null;
      setUsuarioEmail(email);
      if (!session && pathname !== "/login") {
        router.replace("/login");
      }
    });

    return () => {
      activo = false;
      listener.subscription.unsubscribe();
    };
  }, [authActiva, pathname, router]);

  async function cerrarSesion() {
    const supabase = obtenerSupabaseClient();
    if (supabase) {
      await supabase.auth.signOut();
    }
    setUsuarioEmail(null);
    router.replace("/login");
  }

  if (pathname === "/login") {
    return <>{children}</>;
  }

  if (authActiva && (verificando || !usuarioEmail)) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-canvas px-4 text-ink">
        <p className="font-mono text-xs uppercase tracking-widest text-ink-muted">
          Verificando sesión...
        </p>
      </div>
    );
  }

  return (
    <AppShell
      usuarioEmail={usuarioEmail}
      onCerrarSesion={authActiva ? () => void cerrarSesion() : undefined}
    >
      {children}
    </AppShell>
  );
}
