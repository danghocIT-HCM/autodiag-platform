import axios from "axios";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";
const WS_BASE = import.meta.env.VITE_WS_BASE_URL || "ws://localhost:8000/api/v1";
const HEALTH_URL = import.meta.env.VITE_HEALTH_URL || "http://localhost:8000/health";

export const apiClient = axios.create({
  baseURL: API_BASE,
  timeout: 15000,
});

export const getTelemetryWsUrl = (vehicleId) => `${WS_BASE}/ws/telemetry/${vehicleId}`;

export const autoDiagApi = {
  getHealth: () => axios.get(HEALTH_URL).then((r) => r.data),

  // 1. Vehicles & Maintenance
  getVehicles: () => apiClient.get("/vehicles").then((r) => r.data),
  createVehicle: (payload) => apiClient.post("/vehicles", payload).then((r) => r.data),
  getMaintenance: (vehicleId) =>
    apiClient.get(`/vehicles/${vehicleId}/maintenance`).then((r) => r.data),
  addMaintenance: (payload) => apiClient.post("/maintenance", payload).then((r) => r.data),

  // 2. Diagnostics, DTC & AI
  getDtcCatalog: (params = {}) => apiClient.get("/dtc", { params }).then((r) => r.data),
  getSessions: (vehicleId) =>
    apiClient.get("/diagnostics/sessions", { params: { vehicle_id: vehicleId } }).then((r) => r.data),
  runScan: (payload) => apiClient.post("/diagnostics/scan", payload).then((r) => r.data),
  clearDtc: () => apiClient.post("/diagnostics/clear-dtc").then((r) => r.data),

  // 3. Telemetry History
  getTelemetryHistory: (vehicleId, limit = 40) =>
    apiClient.get(`/telemetry/${vehicleId}/history`, { params: { limit } }).then((r) => r.data),

  // 4. Repair Checklist
  getChecklist: (vehicleId, dtcCode = null) =>
    apiClient
      .get(`/checklists/${vehicleId}`, { params: dtcCode ? { dtc_code: dtcCode } : {} })
      .then((r) => r.data),
  updateChecklistItem: (itemId, payload) =>
    apiClient.patch(`/checklists/items/${itemId}`, payload).then((r) => r.data),

  // 5. Actuator Test & Safety Interlock
  getSupportedActuators: () => apiClient.get("/actuators/supported").then((r) => r.data),
  getActuatorLogs: (vehicleId) =>
    apiClient.get("/actuators/logs", { params: { vehicle_id: vehicleId } }).then((r) => r.data),
  testActuator: (payload) => apiClient.post("/actuators/test", payload).then((r) => r.data),
};