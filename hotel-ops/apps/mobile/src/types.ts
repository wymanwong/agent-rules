export type Role = "attendant" | "inspector" | "supervisor" | "admin";

export type Property = {
  id: string;
  name: string;
};

export type AuthUser = {
  id: string;
  email: string;
  display_name: string;
  role: Role;
};

export type AuthSession = {
  token: string;
  refresh_token: string;
  property_id: string;
  user: AuthUser;
  properties: Property[];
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

export type RoomIndicatorItem = {
  location_id: string;
  location_name: string;
  building_name: string;
  floor_name: string;
  category: string;
  room_status_code: string | null;
  stay_status: string;
};

export type RoomIndicatorPage = {
  page: number;
  page_size: number;
  total: number;
  items: RoomIndicatorItem[];
};

export type OfflineAction = "start" | "pause" | "resume" | "complete";

export type OfflineQueueItem = {
  id: string;
  order_id: string;
  action: OfflineAction;
  created_at: string;
  attempts: number;
};
