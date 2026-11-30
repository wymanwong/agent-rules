import type { AuthSession } from "./auth";
import { apiBase } from "./config";

export type LocationRow = {
  id: string;
  property_id: string;
  building_id: string;
  building_name: string;
  floor_id: string;
  floor_name: string;
  name: string;
  category: string;
  kind: string;
};

export type RoomStatusRow = {
  code: string;
  name: string;
  active: boolean;
};

export type LocationTree = {
  property_id: string;
  location_count: number;
  buildings: Array<{
    id: string;
    name: string;
    floors: Array<{ id: string; name: string; level: number; location_count: number }>;
  }>;
};

async function authed(session: AuthSession, path: string, init?: RequestInit) {
  const response = await fetch(`${apiBase()}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${session.token}`,
      ...(init?.headers ?? {}),
    },
  });
  if (!response.ok) {
    throw new Error(`Request failed (${response.status})`);
  }
  return response.json();
}

export function fetchLocations(session: AuthSession): Promise<LocationRow[]> {
  return authed(session, "/api/locations") as Promise<LocationRow[]>;
}

export function fetchLocationTree(session: AuthSession): Promise<LocationTree> {
  return authed(session, "/api/locations/tree") as Promise<LocationTree>;
}

export function fetchRoomStatuses(session: AuthSession): Promise<RoomStatusRow[]> {
  return authed(session, "/api/room-status") as Promise<RoomStatusRow[]>;
}

export function setRoomStatusActive(
  session: AuthSession,
  code: string,
  active: boolean,
): Promise<RoomStatusRow> {
  return authed(session, `/api/room-status/${code}`, {
    method: "PATCH",
    body: JSON.stringify({ active }),
  }) as Promise<RoomStatusRow>;
}

export type CleaningService = {
  id: string;
  name: string;
  preset: boolean;
};

export type CleaningOrder = {
  id: string;
  order_number: string;
  property_id: string;
  location_ids: string[];
  location_names: string[];
  service_ids: string[];
  service_names: string[];
  assigned_to: string | null;
  status: string;
  room_status_code: string | null;
  stay_status: string;
  additional_info: string;
  created_at: string;
  started_at: string | null;
  paused_at: string | null;
  completed_at: string | null;
  legal_actions: string[];
};

export type StatusConsoleRow = {
  location_id: string;
  location_name: string;
  building_name: string;
  floor_name: string;
  stay_status: string;
  room_status_code: string | null;
  kind: string;
  open_order_id: string | null;
  open_order_number: string | null;
};

export type RoomIndicatorPage = {
  page: number;
  page_size: number;
  total: number;
  items: Array<{
    location_id: string;
    location_name: string;
    building_name: string;
    floor_name: string;
    category: string;
    room_status_code: string | null;
    stay_status: string;
  }>;
};

export function fetchCleaningServices(session: AuthSession): Promise<CleaningService[]> {
  return authed(session, "/api/cleaning/services") as Promise<CleaningService[]>;
}

export function fetchCleaningOrders(
  session: AuthSession,
  tab: "today" | "open" | "closed",
): Promise<CleaningOrder[]> {
  return authed(session, `/api/cleaning/orders?tab=${tab}`) as Promise<CleaningOrder[]>;
}

export function createCleaningOrder(
  session: AuthSession,
  body: { location_ids: string[]; service_ids: string[]; additional_info?: string },
): Promise<CleaningOrder> {
  return authed(session, "/api/cleaning/orders", {
    method: "POST",
    body: JSON.stringify(body),
  }) as Promise<CleaningOrder>;
}

export function cleaningOrderAction(
  session: AuthSession,
  orderId: string,
  action: "start" | "pause" | "resume" | "complete",
): Promise<CleaningOrder> {
  return authed(session, `/api/cleaning/orders/${orderId}/${action}`, {
    method: "POST",
  }) as Promise<CleaningOrder>;
}

export function escalateCleaningOrder(
  session: AuthSession,
  orderId: string,
  note: string,
): Promise<CleaningOrder> {
  return authed(session, `/api/cleaning/orders/${encodeURIComponent(orderId)}/escalate`, {
    method: "POST",
    body: JSON.stringify({ note }),
  }) as Promise<CleaningOrder>;
}

export function reassignCleaningOrder(
  session: AuthSession,
  orderId: string,
  assignedTo: string,
): Promise<CleaningOrder> {
  return authed(session, `/api/cleaning/orders/${encodeURIComponent(orderId)}/reassign`, {
    method: "POST",
    body: JSON.stringify({ assigned_to: assignedTo }),
  }) as Promise<CleaningOrder>;
}

export function fetchStatusConsole(
  session: AuthSession,
  view: "private" | "common",
): Promise<StatusConsoleRow[]> {
  return authed(session, `/api/cleaning/status-console?view=${view}`) as Promise<StatusConsoleRow[]>;
}

export function fetchRoomIndicator(
  session: AuthSession,
  page: number,
  pageSize = 42,
): Promise<RoomIndicatorPage> {
  return authed(
    session,
    `/api/cleaning/room-indicator?page=${page}&page_size=${pageSize}`,
  ) as Promise<RoomIndicatorPage>;
}

export type DndMurRow = {
  location_id: string;
  location_name: string;
  building_name: string;
  floor_name: string;
  dnd_activated_at: string | null;
  mur_activated_at: string | null;
  dnd_minutes: number | null;
  mur_minutes: number | null;
  dnd_exceeded: boolean;
  mur_exceeded: boolean;
};

export type JobOrder = {
  id: string;
  order_number: string;
  location_name: string;
  title: string;
  status: string;
  courtesy_call: boolean;
  assigned_to?: string | null;
};

export type LostFound = {
  id: string;
  description: string;
  status: string;
  location_id: string | null;
};

export type PushMessage = {
  id: string;
  kind: string;
  title: string;
  body: string;
  created_at: string;
  recipient_user_ids?: string[];
  delivery_status?: string;
  delivery_detail?: string;
  read?: boolean;
};

export function fetchDndMur(
  session: AuthSession,
  filter: "all" | "active" | "dnd_exceeded" | "mur_exceeded",
): Promise<DndMurRow[]> {
  return authed(session, `/api/dnd-mur?filter=${filter}&threshold_minutes=30`) as Promise<DndMurRow[]>;
}

export function fetchJobs(session: AuthSession): Promise<JobOrder[]> {
  return authed(session, "/api/jobs") as Promise<JobOrder[]>;
}

export function createJob(
  session: AuthSession,
  body: { location_id: string; title: string; courtesy_call?: boolean; due_in_minutes?: number },
): Promise<JobOrder> {
  return authed(session, "/api/jobs", { method: "POST", body: JSON.stringify(body) }) as Promise<JobOrder>;
}

export function markJobPending(session: AuthSession, jobId: string): Promise<JobOrder> {
  return authed(session, `/api/jobs/${jobId}/pending`, { method: "POST" }) as Promise<JobOrder>;
}

export function startJob(session: AuthSession, jobId: string): Promise<JobOrder> {
  return authed(session, `/api/jobs/${encodeURIComponent(jobId)}/start`, {
    method: "POST",
  }) as Promise<JobOrder>;
}

export function completeJob(session: AuthSession, jobId: string): Promise<JobOrder> {
  return authed(session, `/api/jobs/${encodeURIComponent(jobId)}/complete`, {
    method: "POST",
  }) as Promise<JobOrder>;
}

export function reassignJob(session: AuthSession, jobId: string, assignedTo: string): Promise<JobOrder> {
  return authed(session, `/api/jobs/${encodeURIComponent(jobId)}/reassign`, {
    method: "POST",
    body: JSON.stringify({ assigned_to: assignedTo }),
  }) as Promise<JobOrder>;
}

export function setStayStatus(
  session: AuthSession,
  locationId: string,
  stayStatus: string,
): Promise<{ id: string; stay_status: string }> {
  return authed(session, `/api/locations/${encodeURIComponent(locationId)}/stay`, {
    method: "PATCH",
    body: JSON.stringify({ stay_status: stayStatus }),
  }) as Promise<{ id: string; stay_status: string }>;
}

export function fetchStaff(session: AuthSession): Promise<Array<{ id: string; display_name: string; email: string; role: string }>> {
  return authed(session, "/api/staff") as Promise<Array<{ id: string; display_name: string; email: string; role: string }>>;
}

export function markPushRead(session: AuthSession, pushId: string): Promise<PushMessage> {
  return authed(session, `/api/push/${encodeURIComponent(pushId)}/read`, {
    method: "POST",
  }) as Promise<PushMessage>;
}

export function claimLostFound(session: AuthSession, itemId: string): Promise<LostFound> {
  return authed(session, `/api/lost-found/${encodeURIComponent(itemId)}/claim`, {
    method: "POST",
  }) as Promise<LostFound>;
}

export function closeLostFound(session: AuthSession, itemId: string): Promise<LostFound> {
  return authed(session, `/api/lost-found/${encodeURIComponent(itemId)}/close`, {
    method: "POST",
  }) as Promise<LostFound>;
}

export function completeConcierge(session: AuthSession, orderId: string): Promise<ConciergeOrder> {
  return authed(session, `/api/concierge/orders/${encodeURIComponent(orderId)}/complete`, {
    method: "POST",
  }) as Promise<ConciergeOrder>;
}

export function fetchLostFound(session: AuthSession): Promise<LostFound[]> {
  return authed(session, "/api/lost-found") as Promise<LostFound[]>;
}

export function createLostFound(
  session: AuthSession,
  body: { description: string; location_id?: string },
): Promise<LostFound> {
  return authed(session, "/api/lost-found", {
    method: "POST",
    body: JSON.stringify(body),
  }) as Promise<LostFound>;
}

export function fetchPushInbox(session: AuthSession): Promise<PushMessage[]> {
  return authed(session, "/api/push/inbox") as Promise<PushMessage[]>;
}

export function registerPushDevice(session: AuthSession, deviceId: string): Promise<unknown> {
  return authed(session, "/api/push/devices", {
    method: "POST",
    body: JSON.stringify({ device_id: deviceId, platform: "fcm" }),
  });
}

export function tickPush(session: AuthSession): Promise<PushMessage[]> {
  return authed(session, "/api/push/tick", { method: "POST" }) as Promise<PushMessage[]>;
}

export type MatrixPattern = {
  floor_id: string;
  floor_name: string;
  building_name: string;
  attendant_id: string;
  attendant_name: string;
};

export type Tasksheet = {
  attendant_id: string;
  attendant_name: string;
  work_date: string;
  location_count: number;
  order_count: number;
  location_names: string[];
  order_numbers: string[];
};

export type DashboardWidgets = {
  open_cleaning_orders: number;
  dnd_exceeded_rooms: number;
  pending_jobs: number;
  tasksheet_count: number;
  assigned_rooms_today: number;
  open_maintenance_orders?: number;
  open_service_orders?: number;
  open_incidents?: number;
};

export function fetchMatrixPatterns(session: AuthSession): Promise<MatrixPattern[]> {
  return authed(session, "/api/matrix/patterns") as Promise<MatrixPattern[]>;
}

export function runMatrix(session: AuthSession): Promise<Tasksheet[]> {
  return authed(session, "/api/matrix/run", { method: "POST" }) as Promise<Tasksheet[]>;
}

export function fetchTasksheets(session: AuthSession): Promise<Tasksheet[]> {
  return authed(session, "/api/tasksheets") as Promise<Tasksheet[]>;
}

export function fetchDashboardWidgets(session: AuthSession): Promise<DashboardWidgets> {
  return authed(session, "/api/dashboard/widgets") as Promise<DashboardWidgets>;
}

export type PmOrder = {
  id: string;
  asset_id?: string;
  asset_name: string;
  title: string;
  interval_days?: number;
  last_done?: string | null;
  next_due: string;
  due: boolean;
};

export type ConciergeOrder = {
  id: string;
  order_number: string;
  kind: string;
  guest_name: string;
  description: string;
  status: string;
};

export type MapOverlay = {
  floor_id: string;
  floor_name: string;
  building_name: string;
  counts: {
    rooms: number;
    open_cleaning_orders: number;
    open_jobs: number;
    open_maintenance_orders: number;
  };
  cells: Array<{ location_id: string; name: string; x: number; y: number; room_status_code: string | null }>;
};

export type PmCalendar = {
  year: number;
  month: number;
  days: Record<string, Array<{ id: string; title: string; asset_name: string }>>;
};

export type CleaningDashboard = {
  work_date: string;
  by_status: Record<string, number>;
  open_total: number;
  completed: number;
  dnd_active: number;
};

export function fetchPmDue(session: AuthSession): Promise<PmOrder[]> {
  return authed(session, "/api/fm/pm?due_only=true") as Promise<PmOrder[]>;
}

export function fetchPmAll(session: AuthSession): Promise<PmOrder[]> {
  return authed(session, "/api/fm/pm") as Promise<PmOrder[]>;
}

export function createPmOrder(
  session: AuthSession,
  body: { asset_id: string; title: string; interval_days: number },
): Promise<PmOrder> {
  return authed(session, "/api/fm/pm", {
    method: "POST",
    body: JSON.stringify(body),
  }) as Promise<PmOrder>;
}

export function completePmOrder(session: AuthSession, pmId: string): Promise<PmOrder> {
  return authed(session, `/api/fm/pm/${encodeURIComponent(pmId)}/complete`, {
    method: "POST",
  }) as Promise<PmOrder>;
}

export function fetchPmCalendar(
  session: AuthSession,
  year?: number,
  month?: number,
): Promise<PmCalendar> {
  const params = new URLSearchParams();
  if (year != null) params.set("year", String(year));
  if (month != null) params.set("month", String(month));
  const q = params.toString();
  return authed(session, `/api/fm/pm/calendar${q ? `?${q}` : ""}`) as Promise<PmCalendar>;
}

export function fetchCleaningDashboard(session: AuthSession): Promise<CleaningDashboard> {
  return authed(session, "/api/dashboard/cleaning") as Promise<CleaningDashboard>;
}

export function closeIncident(
  session: AuthSession,
  incidentId: string,
): Promise<{ id: string; title: string; status: string }> {
  return authed(session, `/api/duty/incidents/${encodeURIComponent(incidentId)}/close`, {
    method: "POST",
  }) as Promise<{ id: string; title: string; status: string }>;
}

export function investigateIncident(
  session: AuthSession,
  incidentId: string,
): Promise<{ id: string; title: string; status: string }> {
  return authed(session, `/api/duty/incidents/${encodeURIComponent(incidentId)}/investigate`, {
    method: "POST",
  }) as Promise<{ id: string; title: string; status: string }>;
}

export type MaintenanceOrder = {
  id: string;
  location_id: string;
  title: string;
  status: string;
  photo_url: string | null;
  created_at: string;
  started_at: string | null;
};

export type AssetRow = { id: string; name: string; tag: string; location_id: string | null };
export type InventoryRow = {
  id: string;
  name: string;
  quantity: number;
  on_loan: number;
  available: number;
};
export type MeterReading = {
  id: string;
  meter_name: string;
  reading: number;
  unit: string;
  location_id: string | null;
  recorded_at: string;
  recorded_by: string;
};

export function fetchMaintenanceOrders(session: AuthSession): Promise<MaintenanceOrder[]> {
  return authed(session, "/api/maintenance/orders") as Promise<MaintenanceOrder[]>;
}

export function createMaintenanceOrder(
  session: AuthSession,
  body: { location_id: string; title: string },
): Promise<MaintenanceOrder> {
  return authed(session, "/api/maintenance/orders", {
    method: "POST",
    body: JSON.stringify(body),
  }) as Promise<MaintenanceOrder>;
}

export function startMaintenanceOrder(
  session: AuthSession,
  orderId: string,
  photoUrl: string,
): Promise<MaintenanceOrder> {
  return authed(session, `/api/maintenance/orders/${orderId}/start`, {
    method: "POST",
    body: JSON.stringify({ photo_url: photoUrl }),
  }) as Promise<MaintenanceOrder>;
}

export function completeMaintenanceOrder(
  session: AuthSession,
  orderId: string,
): Promise<MaintenanceOrder> {
  return authed(session, `/api/maintenance/orders/${orderId}/complete`, {
    method: "POST",
  }) as Promise<MaintenanceOrder>;
}

export function fetchAssets(session: AuthSession): Promise<AssetRow[]> {
  return authed(session, "/api/fm/assets") as Promise<AssetRow[]>;
}

export function fetchInventory(session: AuthSession): Promise<InventoryRow[]> {
  return authed(session, "/api/fm/inventory") as Promise<InventoryRow[]>;
}

export function loanInventory(
  session: AuthSession,
  itemId: string,
  quantity: number,
): Promise<InventoryRow> {
  return authed(session, `/api/fm/inventory/${itemId}/loan`, {
    method: "POST",
    body: JSON.stringify({ quantity }),
  }) as Promise<InventoryRow>;
}

export function returnInventory(
  session: AuthSession,
  itemId: string,
  quantity: number,
): Promise<InventoryRow> {
  return authed(session, `/api/fm/inventory/${encodeURIComponent(itemId)}/return`, {
    method: "POST",
    body: JSON.stringify({ quantity }),
  }) as Promise<InventoryRow>;
}

export function fetchMeters(session: AuthSession): Promise<MeterReading[]> {
  return authed(session, "/api/fm/meters") as Promise<MeterReading[]>;
}

export function createMeterReading(
  session: AuthSession,
  body: { meter_name: string; reading: number; unit?: string; location_id?: string },
): Promise<MeterReading> {
  return authed(session, "/api/fm/meters", {
    method: "POST",
    body: JSON.stringify(body),
  }) as Promise<MeterReading>;
}

export function fetchConcierge(session: AuthSession): Promise<ConciergeOrder[]> {
  return authed(session, "/api/concierge/orders") as Promise<ConciergeOrder[]>;
}

export function createConcierge(
  session: AuthSession,
  body: { kind: string; guest_name: string; description: string },
): Promise<ConciergeOrder> {
  return authed(session, "/api/concierge/orders", {
    method: "POST",
    body: JSON.stringify(body),
  }) as Promise<ConciergeOrder>;
}

export function fetchMapOverlay(session: AuthSession, floorId: string): Promise<MapOverlay> {
  return authed(session, `/api/map/overlay?floor_id=${encodeURIComponent(floorId)}`) as Promise<MapOverlay>;
}

export type DutyLog = {
  id: string;
  body: string;
  created_at: string;
  author_id: string;
  author_name?: string;
};

export type IncidentRow = {
  id: string;
  title: string;
  status: string;
  notes: string;
  created_at: string;
};

export function fetchDutyLogs(session: AuthSession): Promise<DutyLog[]> {
  return authed(session, "/api/duty/log") as Promise<DutyLog[]>;
}

export function createDutyLog(session: AuthSession, body: string): Promise<DutyLog> {
  return authed(session, "/api/duty/log", {
    method: "POST",
    body: JSON.stringify({ body }),
  }) as Promise<DutyLog>;
}

export function fetchIncidents(session: AuthSession): Promise<IncidentRow[]> {
  return authed(session, "/api/duty/incidents") as Promise<IncidentRow[]>;
}

export function createIncident(
  session: AuthSession,
  title: string,
): Promise<{ id: string; title: string; status: string }> {
  return authed(session, "/api/duty/incidents", {
    method: "POST",
    body: JSON.stringify({ title }),
  }) as Promise<{ id: string; title: string; status: string }>;
}
