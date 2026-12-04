// 메인 TSX

import { useState } from "react";
import { createRoot } from "react-dom/client";
import "./index.css";
import Chat from "./Chat";
import { LoginForm } from "@/components/login-form";

type Session = {
  accessToken: string;
  userId: string;
};

function App() {
  const [session, setSession] = useState<Session | null>(null);

  if (!session?.accessToken || !session.userId) {
    return (
      <div className="flex min-h-svh flex-col items-center justify-center bg-muted p-6 md:p-10">
        <div className="w-full max-w-sm md:max-w-4xl">
          <LoginForm
            onLogin={(nextSession) => {
              if (nextSession.accessToken && nextSession.userId) {
                setSession(nextSession);
              }
            }}
          />
        </div>
      </div>
    );
  }

  return (
    <main style={{ display: "flex", flexDirection: "column", height: "calc(100dvh - 16px)", maxWidth: 760, marginInline: "auto", paddingInline: 12, boxSizing: "border-box", fontFamily: "system-ui, sans-serif" }}>
      <h1>내비서</h1>
      <Chat />
    </main>
  );
}

createRoot(document.getElementById("root")!).render(<App />);
