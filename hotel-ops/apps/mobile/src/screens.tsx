import { useEffect, useState } from "react";
import {
  ActivityIndicator,
  FlatList,
  Pressable,
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import { escalateOrder, fetchJobs, fetchMyOrders, fetchOrder, fetchRoomIndicator, orderAction, type JobRow } from "./api";
import { playStatusCue } from "./audio";
import { authenticate } from "./auth";
import { flushOfflineQueue } from "./sync";
import { colors } from "./theme";
import type { AuthSession, CleaningOrder, RoomIndicatorItem } from "./types";

type Nav =
  | { name: "orders" }
  | { name: "detail"; orderId: string }
  | { name: "indicator" }
  | { name: "jobs" };

export function LoginScreen({ onLoggedIn }: { onLoggedIn: (s: AuthSession) => void }) {
  const [email, setEmail] = useState("attendant@example.com");
  const [password, setPassword] = useState("password");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function onSubmit() {
    setBusy(true);
    setError(null);
    try {
      onLoggedIn(await authenticate(email.trim(), password));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <SafeAreaView style={styles.shell}>
      <View style={styles.loginCard}>
        <Text style={styles.brand}>HotelOps</Text>
        <Text style={styles.muted}>Floor attendant · session timeout off</Text>
        <TextInput
          autoCapitalize="none"
          keyboardType="email-address"
          value={email}
          onChangeText={setEmail}
          placeholder="Email"
          placeholderTextColor={colors.muted}
          style={styles.input}
        />
        <TextInput
          secureTextEntry
          value={password}
          onChangeText={setPassword}
          placeholder="Password"
          placeholderTextColor={colors.muted}
          style={styles.input}
        />
        {error ? <Text style={styles.danger}>{error}</Text> : null}
        <Pressable style={styles.button} onPress={onSubmit} disabled={busy}>
          <Text style={styles.buttonText}>{busy ? "Signing in…" : "Sign in"}</Text>
        </Pressable>
      </View>
    </SafeAreaView>
  );
}

export function FloorApp({
  session,
  onSignOut,
}: {
  session: AuthSession;
  onSignOut: () => void;
}) {
  const [nav, setNav] = useState<Nav>({ name: "orders" });

  return (
    <SafeAreaView style={styles.shell}>
      <View style={styles.header}>
        <View>
          <Text style={styles.brandSmall}>HotelOps</Text>
          <Text style={styles.muted}>
            {session.user.display_name} · {session.user.role}
          </Text>
        </View>
        <View style={styles.headerActions}>
          <Pressable style={styles.chip} onPress={() => setNav({ name: "orders" })}>
            <Text style={styles.chipText}>My Orders</Text>
          </Pressable>
          <Pressable style={styles.chip} onPress={() => setNav({ name: "indicator" })}>
            <Text style={styles.chipText}>Indicator</Text>
          </Pressable>
          <Pressable style={styles.chip} onPress={() => setNav({ name: "jobs" })}>
            <Text style={styles.chipText}>Jobs</Text>
          </Pressable>
          <Pressable style={styles.chip} onPress={onSignOut}>
            <Text style={styles.chipText}>Sign out</Text>
          </Pressable>
        </View>
      </View>
      {nav.name === "orders" ? (
        <MyOrdersScreen session={session} onOpen={(id) => setNav({ name: "detail", orderId: id })} />
      ) : null}
      {nav.name === "detail" ? (
        <OrderDetailScreen
          session={session}
          orderId={nav.orderId}
          onBack={() => setNav({ name: "orders" })}
        />
      ) : null}
      {nav.name === "indicator" ? <RoomIndicatorScreen session={session} /> : null}
      {nav.name === "jobs" ? <JobsScreen session={session} /> : null}
    </SafeAreaView>
  );
}

function JobsScreen({ session }: { session: AuthSession }) {
  const [jobs, setJobs] = useState<JobRow[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    fetchJobs(session)
      .then((rows) => {
        if (!cancelled) setJobs(rows);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load jobs");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [session]);

  return (
    <View style={styles.panel}>
      <Text style={styles.title}>Jobs</Text>
      <Text style={styles.muted}>Property job board (read)</Text>
      {error ? <Text style={styles.danger}>{error}</Text> : null}
      {loading ? <ActivityIndicator color={colors.text} /> : null}
      <FlatList
        data={jobs}
        keyExtractor={(item) => item.id}
        contentContainerStyle={{ gap: 10, paddingVertical: 12 }}
        ListEmptyComponent={!loading ? <Text style={styles.muted}>No jobs</Text> : undefined}
        renderItem={({ item }) => (
          <View style={styles.card}>
            <Text style={styles.cardTitle}>{item.order_number || item.id}</Text>
            <Text style={styles.muted}>
              {item.title} · {item.status}
              {item.courtesy_call ? " · courtesy" : ""}
            </Text>
          </View>
        )}
      />
    </View>
  );
}

function MyOrdersScreen({
  session,
  onOpen,
}: {
  session: AuthSession;
  onOpen: (orderId: string) => void;
}) {
  const [orders, setOrders] = useState<CleaningOrder[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadMs, setLoadMs] = useState<number | null>(null);
  const [syncNote, setSyncNote] = useState<string | null>(null);

  async function reload() {
    const started = performance.now();
    setLoading(true);
    try {
      const rows = await fetchMyOrders(session);
      setOrders(rows);
      setLoadMs(performance.now() - started);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    let cancelled = false;
    reload().catch((err: unknown) => {
      if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load");
    });
    return () => {
      cancelled = true;
    };
  }, [session]);

  async function onSync() {
    setError(null);
    setSyncNote(null);
    try {
      const result = await flushOfflineQueue(session);
      setSyncNote(`Synced ${result.synced} · remaining ${result.remaining}`);
      await reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sync failed");
    }
  }

  return (
    <View style={styles.panel}>
      <Text style={styles.title}>My Orders</Text>
      <Text style={styles.muted}>
        Today · assigned to you
        {loadMs != null ? ` · ${loadMs.toFixed(0)} ms` : ""}
      </Text>
      <Pressable style={styles.chip} onPress={onSync}>
        <Text style={styles.chipText}>Sync offline queue</Text>
      </Pressable>
      {syncNote ? <Text style={styles.ok}>{syncNote}</Text> : null}
      {error ? <Text style={styles.danger}>{error}</Text> : null}
      {loading ? <ActivityIndicator color={colors.text} /> : null}
      <FlatList
        data={orders}
        keyExtractor={(item) => item.id}
        contentContainerStyle={{ gap: 10, paddingVertical: 12 }}
        ListEmptyComponent={
          !loading ? <Text style={styles.muted}>No assigned orders today</Text> : undefined
        }
        renderItem={({ item }) => (
          <Pressable style={styles.card} onPress={() => onOpen(item.id)}>
            <Text style={styles.cardTitle}>{item.order_number}</Text>
            <Text style={styles.muted}>{item.location_names.join(", ")}</Text>
            <Text style={styles.muted}>
              {item.status} · {item.room_status_code ?? "—"}
            </Text>
          </Pressable>
        )}
      />
    </View>
  );
}

function OrderDetailScreen({
  session,
  orderId,
  onBack,
}: {
  session: AuthSession;
  orderId: string;
  onBack: () => void;
}) {
  const [order, setOrder] = useState<CleaningOrder | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let cancelled = false;
    fetchOrder(session, orderId)
      .then((row) => {
        if (!cancelled) setOrder(row);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load");
      });
    return () => {
      cancelled = true;
    };
  }, [session, orderId]);

  async function onAction(action: "start" | "pause" | "resume" | "complete") {
    setBusy(true);
    setError(null);
    try {
      const next = await orderAction(session, orderId, action);
      setOrder(next);
      if (action === "start") playStatusCue("started");
      if (action === "pause") playStatusCue("paused");
      if (action === "complete") playStatusCue("completed");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Action failed");
    } finally {
      setBusy(false);
    }
  }

  if (!order) {
    return (
      <View style={styles.panel}>
        <Pressable onPress={onBack}>
          <Text style={styles.link}>← Back</Text>
        </Pressable>
        {error ? <Text style={styles.danger}>{error}</Text> : <ActivityIndicator color={colors.text} />}
      </View>
    );
  }

  return (
    <ScrollView contentContainerStyle={styles.panel}>
      <Pressable onPress={onBack}>
        <Text style={styles.link}>← Back</Text>
      </Pressable>
      <Text style={styles.title}>{order.order_number}</Text>
      <Text style={styles.muted}>{order.location_names.join(", ")}</Text>
      <Text style={styles.muted}>{order.service_names.join(", ")}</Text>
      <Text style={styles.cardTitle}>
        {order.status} · {order.room_status_code ?? "—"} · {order.stay_status}
      </Text>
      {order.additional_info ? <Text style={styles.muted}>{order.additional_info}</Text> : null}
      {error ? <Text style={styles.danger}>{error}</Text> : null}
      <View style={styles.actions}>
        {(["start", "pause", "resume", "complete"] as const)
          .filter((a) => order.legal_actions.includes(a))
          .map((action) => (
            <Pressable
              key={action}
              style={styles.button}
              disabled={busy}
              onPress={() => onAction(action)}
            >
              <Text style={styles.buttonText}>{action}</Text>
            </Pressable>
          ))}
        {order.status !== "COMPLETE" && order.status !== "CANCELLED" ? (
          <Pressable
            style={styles.button}
            disabled={busy}
            onPress={async () => {
              setBusy(true);
              setError(null);
              try {
                setOrder(await escalateOrder(session, orderId, "Floor escalate — guest waiting"));
              } catch (err) {
                setError(err instanceof Error ? err.message : "Escalate failed");
              } finally {
                setBusy(false);
              }
            }}
          >
            <Text style={styles.buttonText}>escalate</Text>
          </Pressable>
        ) : null}
      </View>
    </ScrollView>
  );
}

function RoomIndicatorScreen({ session }: { session: AuthSession }) {
  const [page, setPage] = useState(1);
  const [items, setItems] = useState<RoomIndicatorItem[]>([]);
  const [total, setTotal] = useState(0);
  const [pageSize, setPageSize] = useState(42);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetchRoomIndicator(session, page)
      .then((data) => {
        if (cancelled) return;
        setItems(data.items);
        setTotal(data.total);
        setPageSize(data.page_size);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load");
      });
    return () => {
      cancelled = true;
    };
  }, [session, page]);

  const totalPages = Math.max(1, Math.ceil(total / pageSize));

  return (
    <View style={styles.panel}>
      <Text style={styles.title}>Room Indicator</Text>
      <Text style={styles.muted}>
        Read-only · page {page} of {totalPages} · {total} rooms
      </Text>
      {error ? <Text style={styles.danger}>{error}</Text> : null}
      <FlatList
        data={items}
        keyExtractor={(item) => item.location_id}
        numColumns={3}
        contentContainerStyle={{ gap: 8, paddingVertical: 12 }}
        columnWrapperStyle={{ gap: 8 }}
        renderItem={({ item }) => (
          <View style={styles.tile}>
            <Text style={styles.cardTitle}>{item.location_name}</Text>
            <Text style={styles.mutedSmall}>
              {item.building_name} · {item.floor_name}
            </Text>
            <Text style={styles.mutedSmall}>
              {item.room_status_code ?? "—"} · {item.stay_status}
            </Text>
          </View>
        )}
      />
      <View style={styles.actions}>
        <Pressable
          style={styles.chip}
          disabled={page <= 1}
          onPress={() => setPage((p) => Math.max(1, p - 1))}
        >
          <Text style={styles.chipText}>Previous</Text>
        </Pressable>
        <Pressable
          style={styles.chip}
          disabled={page >= totalPages}
          onPress={() => setPage((p) => p + 1)}
        >
          <Text style={styles.chipText}>Next</Text>
        </Pressable>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  shell: { flex: 1, backgroundColor: colors.bg },
  loginCard: {
    margin: 24,
    marginTop: 80,
    padding: 20,
    gap: 12,
    backgroundColor: colors.panel,
    borderColor: colors.border,
    borderWidth: 1,
  },
  header: {
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderBottomWidth: 1,
    borderBottomColor: colors.border,
    gap: 10,
  },
  headerActions: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  panel: { flex: 1, padding: 16, gap: 8 },
  brand: { color: colors.text, fontSize: 32, fontFamily: "serif" },
  brandSmall: { color: colors.text, fontSize: 22, fontFamily: "serif" },
  title: { color: colors.text, fontSize: 24, fontWeight: "600" },
  muted: { color: colors.muted },
  mutedSmall: { color: colors.muted, fontSize: 12 },
  danger: { color: colors.danger },
  ok: { color: colors.ok },
  input: {
    borderWidth: 1,
    borderColor: colors.border,
    color: colors.text,
    paddingHorizontal: 12,
    paddingVertical: 10,
  },
  button: {
    backgroundColor: colors.accent,
    paddingHorizontal: 14,
    paddingVertical: 12,
  },
  buttonText: { color: colors.accentInk, fontWeight: "600", textAlign: "center" },
  chip: {
    borderWidth: 1,
    borderColor: colors.border,
    paddingHorizontal: 10,
    paddingVertical: 8,
  },
  chipText: { color: colors.text },
  card: {
    borderWidth: 1,
    borderColor: colors.border,
    backgroundColor: colors.panel,
    padding: 12,
    gap: 4,
  },
  cardTitle: { color: colors.text, fontWeight: "600" },
  actions: { flexDirection: "row", flexWrap: "wrap", gap: 8, marginTop: 12 },
  link: { color: colors.ok, marginBottom: 8 },
  tile: {
    flex: 1,
    minWidth: "30%",
    borderWidth: 1,
    borderColor: colors.border,
    backgroundColor: colors.panel,
    padding: 8,
    gap: 2,
  },
});
