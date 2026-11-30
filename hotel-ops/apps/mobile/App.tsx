import { StatusBar } from "expo-status-bar";
import { useEffect, useState } from "react";
import { ActivityIndicator, View } from "react-native";
import { clearSession, loadSession, SESSION_TIMEOUT_MS } from "./src/auth";
import { FloorApp, LoginScreen } from "./src/screens";
import { colors } from "./src/theme";
import type { AuthSession } from "./src/types";

export default function App() {
  const [session, setSession] = useState<AuthSession | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let cancelled = false;
    loadSession().then((saved) => {
      if (!cancelled) {
        setSession(saved);
        setReady(true);
      }
    });
    // Explicit: session timeout OFF (SESSION_TIMEOUT_MS === 0)
    void SESSION_TIMEOUT_MS;
    return () => {
      cancelled = true;
    };
  }, []);

  if (!ready) {
    return (
      <View style={{ flex: 1, backgroundColor: colors.bg, justifyContent: "center" }}>
        <ActivityIndicator color={colors.text} />
        <StatusBar style="light" />
      </View>
    );
  }

  if (!session) {
    return (
      <>
        <LoginScreen onLoggedIn={setSession} />
        <StatusBar style="light" />
      </>
    );
  }

  return (
    <>
      <FloorApp
        session={session}
        onSignOut={async () => {
          await clearSession();
          setSession(null);
        }}
      />
      <StatusBar style="light" />
    </>
  );
}
