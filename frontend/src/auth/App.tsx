import { useEffect, useRef, useState, type FormEvent } from "react";
import { api, ApiError, type User } from "../shared/api";
import "./styles.css";
import { Workspace } from "../trips/Workspace";
import { JoinPage } from "../invitations/JoinPage";

function Brand() {
  return (
    <div className="brand">
      <svg width="40" height="40" viewBox="0 0 40 40" aria-hidden="true">
        <rect width="40" height="40" rx="12" fill="#0E7C66" />
        <path
          d="M11 28C11 15 29 28 27 13"
          fill="none"
          stroke="white"
          strokeWidth="2"
          strokeDasharray="3 3"
        />
        <circle cx="11" cy="28" r="3" fill="white" />
        <path
          d="M27 8a5 5 0 0 0-5 5c0 4 5 8 5 8s5-4 5-8a5 5 0 0 0-5-5"
          fill="#E86A33"
        />
      </svg>
      <span>
        Travel<span className="mate">Mate</span>
      </span>
    </div>
  );
}
export function App() {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const [mode, setMode] = useState(
    location.pathname === "/register" ? "register" : "login",
  );
  const submitting = useRef(false);
  useEffect(() => {
    let active = true;
    api("me")
      .then((data) => {
        if (active && data) setUser(data.user);
      })
      .catch((reason) => {
        if (active && !(reason instanceof ApiError && reason.status === 401))
          setError(new ApiError(0, "network", "Не удалось выполнить запрос"));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);
  function failed(reason: unknown) {
    setError(
      reason instanceof ApiError
        ? reason
        : new ApiError(0, "network", "Не удалось выполнить запрос"),
    );
  }
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting.current) return;
    submitting.current = true;
    setBusy(true);
    setError(null);
    const form = new FormData(event.currentTarget);
    try {
      const data = await api(mode, {
        email: String(form.get("email") || ""),
        password: String(form.get("password") || ""),
      });
      if (data) {
        setUser(data.user);
        const invitation = new URLSearchParams(location.search).get("join");
        history.replaceState(
          null,
          "",
          invitation ? `/join/${encodeURIComponent(invitation)}` : "/",
        );
      }
    } catch (reason) {
      failed(reason);
    } finally {
      submitting.current = false;
      setBusy(false);
    }
  }
  async function logout() {
    if (submitting.current) return;
    submitting.current = true;
    setBusy(true);
    setError(null);
    try {
      await api("logout", null);
      setUser(null);
      setMode("login");
      history.replaceState(null, "", "/login");
    } catch (reason) {
      if (reason instanceof ApiError && reason.status === 401) {
        setUser(null);
        setMode("login");
        history.replaceState(null, "", "/login");
      } else failed(reason);
    } finally {
      submitting.current = false;
      setBusy(false);
    }
  }
  if (loading)
    return (
      <main className="auth">
        <Brand />
        <p role="status">Загрузка</p>
      </main>
    );
  const invitation = location.pathname.match(/^\/join\/([^/]+)$/)?.[1];
  if (invitation)
    return (
      <main className="auth">
        <Brand />
        <JoinPage token={decodeURIComponent(invitation)} user={user} />
      </main>
    );
  const joinQuery = new URLSearchParams(location.search).get("join");
  const suffix = joinQuery ? `?join=${encodeURIComponent(joinQuery)}` : "";
  if (user)
    return (
      <main className="shell">
        <header>
          <Brand />
          <div className="account">
            <span>{user.email}</span>
            <button className="secondary" disabled={busy} onClick={logout}>
              Выйти
            </button>
          </div>
        </header>
        {error && (
          <p className="error" role="alert">
            {error.message}
          </p>
        )}
        <Workspace user={user} />
      </main>
    );
  const emailError =
    error?.code === "email_taken" || error?.fields.includes("email");
  const passwordError = error?.fields.includes("password");
  return (
    <main className="auth">
      <Brand />
      {mode === "register" && (
        <p className="intro">
          Планируйте поездку вместе — один маршрут на всю группу
        </p>
      )}
      <section className="card">
        <h1>{mode === "register" ? "Регистрация" : "Вход"}</h1>
        <form onSubmit={submit} noValidate aria-busy={busy}>
          <label htmlFor="email">Электронная почта</label>
          <input
            id="email"
            name="email"
            type="text"
            inputMode="email"
            autoComplete="email"
            disabled={busy}
            aria-invalid={Boolean(emailError)}
            aria-describedby={emailError ? "email-error" : undefined}
          />
          {emailError && (
            <p id="email-error" className="field-error" role="alert">
              {error?.message}
            </p>
          )}
          <label htmlFor="password">Пароль</label>
          <input
            id="password"
            name="password"
            type="password"
            autoComplete={
              mode === "register" ? "new-password" : "current-password"
            }
            disabled={busy}
            aria-invalid={Boolean(passwordError)}
            aria-describedby={passwordError ? "password-error" : undefined}
          />
          {passwordError && (
            <p id="password-error" className="field-error" role="alert">
              {error?.message}
            </p>
          )}
          {error && !emailError && !passwordError && (
            <p className="error" role="alert">
              {error.message}
            </p>
          )}
          <button type="submit" disabled={busy}>
            {mode === "register" ? "Зарегистрироваться" : "Войти"}
          </button>
        </form>
        <a
          className="switch"
          href={(mode === "register" ? "/login" : "/register") + suffix}
        >
          {mode === "register"
            ? "Уже есть аккаунт? Войти"
            : "Нет аккаунта? Зарегистрироваться"}
        </a>
      </section>
    </main>
  );
}
