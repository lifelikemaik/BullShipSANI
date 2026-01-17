const API_BASE = import.meta.env.VITE_API_URL ? `${import.meta.env.VITE_API_URL}/api` : '/api';

// Auth token storage
const TOKEN_KEY = 'bullship_token';

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken(): void {
  localStorage.removeItem(TOKEN_KEY);
}

// Auth API functions
export async function login(username: string, password: string): Promise<{ token: string; username: string }> {
  const response = await fetch(`${API_BASE}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password }),
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Login failed' }));
    throw new Error(error.detail || 'Login failed');
  }
  const data = await response.json();
  setToken(data.token);
  return data;
}

export async function logout(): Promise<void> {
  const token = getToken();
  if (token) {
    try {
      await fetch(`${API_BASE}/auth/logout`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
      });
    } catch {
      // Ignore errors on logout
    }
  }
  clearToken();
}

export async function checkAuth(): Promise<boolean> {
  const token = getToken();
  if (!token) return false;
  try {
    const response = await fetch(`${API_BASE}/auth/me`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    return response.ok;
  } catch {
    return false;
  }
}

// Types matching the backend schemas
export type FreightMode = 'sea' | 'air' | 'unknown';
export type ContainerSize = '20ft' | '40ft';
export type RequestStatus = 'complete' | 'incomplete';
export type AgentStatus = 'pending' | 'processing' | 'awaiting_clarification' | 'quoted' | 'error';
export type ActivityType =
  | 'received'
  | 'parsing'
  | 'parsed'
  | 'looking_up_rates'
  | 'calculating_quote'
  | 'quote_ready'
  | 'sending_quote'
  | 'quote_sent'
  | 'clarification_needed'
  | 'human_responded'
  | 'error';

export interface AgentActivity {
  id: number;
  quote_request_id: number;
  activity_type: ActivityType;
  message: string;
  details: string | null;
  created_at: string;
}

export interface Route {
  id: number;
  quote_request_id: number;
  origin_raw: string;
  origin_normalized: string | null;
  origin_code: string | null;
  origin_country: string | null;
  destination_raw: string;
  destination_normalized: string | null;
  destination_code: string | null;
  destination_country: string | null;
  mode: FreightMode;
  container_size: ContainerSize | null;
  container_quantity: number | null;
  weight_kg: string | null;
  volume_cbm: string | null;
  commodity: string | null;
}

export interface QuoteRequest {
  id: number;
  sender_email: string;
  sender_name: string | null;
  recipient_email: string;
  subject: string;
  body: string;
  status: RequestStatus;
  agent_status: AgentStatus;
  requires_human_review: boolean;
  clarification_reason: string | null;
  received_at: string;
  created_at: string;
  updated_at: string | null;
  routes: Route[];
  activity_log: AgentActivity[];
}

export interface QuoteRequestListItem {
  id: number;
  sender_email: string;
  sender_name: string | null;
  subject: string;
  status: RequestStatus;
  agent_status: AgentStatus;
  requires_human_review: boolean;
  received_at: string;
  created_at: string;
  route_count: number;
}

export interface QuoteLineItem {
  id: number;
  sent_quote_id: number;
  origin: string;
  destination: string;
  mode: FreightMode;
  base_rate: string;
  total: string;
  transit_days: number | null;
  container_size: ContainerSize | null;
  container_quantity: number | null;
  chargeable_weight_kg: string | null;
  rate_per_kg: string | null;
  min_charge: string | null;
}

export interface SentQuote {
  id: number;
  quote_request_id: number;
  grand_total: string;
  currency: string;
  sent_at: string;
  notes: string | null;
  line_items: QuoteLineItem[];
}

export interface SentQuoteListItem {
  id: number;
  quote_request_id: number;
  grand_total: string;
  currency: string;
  sent_at: string;
  line_item_count: number;
}

// API functions
async function handleResponse<T>(response: Response): Promise<T> {
  if (response.status === 401) {
    clearToken();
    window.location.reload();
    throw new Error('Session expired');
  }
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'An error occurred' }));
    throw new Error(error.detail || 'An error occurred');
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return response.json();
}

function authHeaders(): HeadersInit {
  const token = getToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function authFetch(url: string, options: RequestInit = {}): Promise<Response> {
  return fetch(url, {
    ...options,
    headers: {
      ...authHeaders(),
      ...options.headers,
    },
  });
}

// Quote Requests
export async function getQuoteRequests(params?: {
  status?: RequestStatus;
  agent_status?: AgentStatus;
  requires_human_review?: boolean;
}): Promise<QuoteRequestListItem[]> {
  const searchParams = new URLSearchParams();
  if (params?.status) searchParams.append('status', params.status);
  if (params?.agent_status) searchParams.append('agent_status', params.agent_status);
  if (params?.requires_human_review !== undefined) {
    searchParams.append('requires_human_review', String(params.requires_human_review));
  }
  const response = await authFetch(`${API_BASE}/quote-requests?${searchParams}`);
  return handleResponse(response);
}

export async function getQuoteRequest(id: number): Promise<QuoteRequest> {
  const response = await authFetch(`${API_BASE}/quote-requests/${id}`);
  return handleResponse(response);
}

export async function updateQuoteRequest(
  id: number,
  data: {
    status?: RequestStatus;
    agent_status?: AgentStatus;
    requires_human_review?: boolean;
    clarification_reason?: string;
  }
): Promise<QuoteRequest> {
  const response = await authFetch(`${API_BASE}/quote-requests/${id}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  return handleResponse(response);
}

export async function deleteQuoteRequest(id: number): Promise<void> {
  const response = await authFetch(`${API_BASE}/quote-requests/${id}`, {
    method: 'DELETE',
  });
  return handleResponse(response);
}

// Sent Quotes
export async function getSentQuotes(quoteRequestId?: number): Promise<SentQuoteListItem[]> {
  const params = new URLSearchParams();
  if (quoteRequestId) params.append('quote_request_id', quoteRequestId.toString());
  const response = await authFetch(`${API_BASE}/quotes?${params}`);
  return handleResponse(response);
}

export async function getSentQuote(id: number): Promise<SentQuote> {
  const response = await authFetch(`${API_BASE}/quotes/${id}`);
  return handleResponse(response);
}

export async function deleteSentQuote(id: number): Promise<void> {
  const response = await authFetch(`${API_BASE}/quotes/${id}`, {
    method: 'DELETE',
  });
  return handleResponse(response);
}

// Rate Sheet types
export type RateSheetMode = 'sea' | 'air' | 'both';
export type ParsingStatus = 'pending' | 'parsing' | 'parsed' | 'error';

export interface ParsedSeaRate {
  id: number;
  rate_sheet_id: number;
  origin: string;
  destination: string;
  price_20ft: string;
  price_40ft: string;
  transit_days: number;
}

export interface ParsedAirRate {
  id: number;
  rate_sheet_id: number;
  origin: string;
  destination: string;
  rate_per_kg: string;
  min_charge: string;
  transit_days: number;
}

export interface LocationAlias {
  id: number;
  rate_sheet_id: number;
  alias: string;
  canonical_name: string;
}

export interface RateSheet {
  id: number;
  name: string;
  description: string | null;
  filename: string;
  file_path: string;
  file_size: number | null;
  mode: RateSheetMode;
  carrier: string | null;
  valid_from: string | null;
  valid_to: string | null;
  is_active: boolean;
  parsing_status: ParsingStatus;
  parsing_error: string | null;
  parsed_at: string | null;
  uploaded_at: string;
  created_at: string;
  updated_at: string | null;
}

export interface RateSheetDetail extends RateSheet {
  sea_rates: ParsedSeaRate[];
  air_rates: ParsedAirRate[];
  location_aliases: LocationAlias[];
}

export interface RateSheetListItem {
  id: number;
  name: string;
  mode: RateSheetMode;
  carrier: string | null;
  filename: string;
  file_size: number | null;
  is_active: boolean;
  parsing_status: ParsingStatus;
  valid_from: string | null;
  valid_to: string | null;
  uploaded_at: string;
  sea_rate_count: number;
  air_rate_count: number;
}

// Rate Sheet API functions
export async function getRateSheets(params?: {
  mode?: RateSheetMode;
  is_active?: boolean;
}): Promise<RateSheetListItem[]> {
  const searchParams = new URLSearchParams();
  if (params?.mode) searchParams.append('mode', params.mode);
  if (params?.is_active !== undefined) {
    searchParams.append('is_active', String(params.is_active));
  }
  const response = await authFetch(`${API_BASE}/rate-sheets?${searchParams}`);
  return handleResponse(response);
}

export async function getRateSheet(id: number): Promise<RateSheetDetail> {
  const response = await authFetch(`${API_BASE}/rate-sheets/${id}`);
  return handleResponse(response);
}

export async function getActiveRateSheet(): Promise<RateSheetDetail | null> {
  const response = await authFetch(`${API_BASE}/rate-sheets/active`);
  return handleResponse(response);
}

export async function uploadRateSheet(
  file: File,
  data: {
    name: string;
    description?: string;
    mode?: RateSheetMode;
    carrier?: string;
    valid_from?: string;
    valid_to?: string;
  }
): Promise<RateSheet> {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('name', data.name);
  if (data.description) formData.append('description', data.description);
  if (data.mode) formData.append('mode', data.mode);
  if (data.carrier) formData.append('carrier', data.carrier);
  if (data.valid_from) formData.append('valid_from', data.valid_from);
  if (data.valid_to) formData.append('valid_to', data.valid_to);

  const response = await authFetch(`${API_BASE}/rate-sheets`, {
    method: 'POST',
    body: formData,
  });
  return handleResponse(response);
}

export async function updateRateSheet(
  id: number,
  data: {
    name?: string;
    description?: string;
    mode?: RateSheetMode;
    carrier?: string;
    valid_from?: string;
    valid_to?: string;
    is_active?: boolean;
  }
): Promise<RateSheet> {
  const response = await authFetch(`${API_BASE}/rate-sheets/${id}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  return handleResponse(response);
}

export async function activateRateSheet(id: number): Promise<RateSheet> {
  const response = await authFetch(`${API_BASE}/rate-sheets/${id}/activate`, {
    method: 'POST',
  });
  return handleResponse(response);
}

export async function deleteRateSheet(id: number): Promise<void> {
  const response = await authFetch(`${API_BASE}/rate-sheets/${id}`, {
    method: 'DELETE',
  });
  return handleResponse(response);
}

export async function parseRateSheet(id: number): Promise<RateSheet> {
  const response = await authFetch(`${API_BASE}/rate-sheets/${id}/parse`, {
    method: 'POST',
  });
  return handleResponse(response);
}

// SOP types
export type SOPModeRestriction = 'sea' | 'air';

export interface VolumeDiscountTier {
  min_containers: number;
  max_containers: number | null;
  discount_percent: string;
}

export interface SpecialFee {
  condition: string;
  fee_amount: string;
  description: string | null;
}

export interface OutputPreferences {
  show_transit_time: boolean;
  show_weight_breakdown: boolean;
  hide_margin: boolean;
  show_subtotals: boolean;
}

export interface SOP {
  id: number;
  customer_name: string;
  customer_email: string;
  account_type: string | null;
  filename: string | null;
  file_path: string | null;
  file_size: number | null;
  mode_restriction: SOPModeRestriction | null;
  discount_percent: string | null;
  margin_percent: string | null;
  volume_discounts: VolumeDiscountTier[] | null;
  allowed_origins: string[] | null;
  allowed_destinations: string[] | null;
  special_fees: SpecialFee[] | null;
  output_preferences: OutputPreferences | null;
  rules_text: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string | null;
}

export interface SOPListItem {
  id: number;
  customer_name: string;
  customer_email: string;
  account_type: string | null;
  mode_restriction: SOPModeRestriction | null;
  discount_percent: string | null;
  is_active: boolean;
  created_at: string;
}

// SOP API functions
export async function getSOPs(params?: {
  is_active?: boolean;
  customer_email?: string;
}): Promise<SOPListItem[]> {
  const searchParams = new URLSearchParams();
  if (params?.is_active !== undefined) {
    searchParams.append('is_active', String(params.is_active));
  }
  if (params?.customer_email) {
    searchParams.append('customer_email', params.customer_email);
  }
  const response = await authFetch(`${API_BASE}/sops?${searchParams}`);
  return handleResponse(response);
}

export async function getSOP(id: number): Promise<SOP> {
  const response = await authFetch(`${API_BASE}/sops/${id}`);
  return handleResponse(response);
}

export async function uploadSOP(
  data: {
    customer_name: string;
    customer_email: string;
    account_type?: string;
    mode_restriction?: SOPModeRestriction;
    discount_percent?: number;
    margin_percent?: number;
    rules_text?: string;
  },
  file?: File
): Promise<SOP> {
  const formData = new FormData();
  if (file) {
    formData.append('file', file);
  }
  formData.append('customer_name', data.customer_name);
  formData.append('customer_email', data.customer_email);
  if (data.account_type) formData.append('account_type', data.account_type);
  if (data.mode_restriction) formData.append('mode_restriction', data.mode_restriction);
  if (data.discount_percent !== undefined) formData.append('discount_percent', String(data.discount_percent));
  if (data.margin_percent !== undefined) formData.append('margin_percent', String(data.margin_percent));
  if (data.rules_text) formData.append('rules_text', data.rules_text);

  const response = await authFetch(`${API_BASE}/sops`, {
    method: 'POST',
    body: formData,
  });
  return handleResponse(response);
}

export async function updateSOP(
  id: number,
  data: {
    customer_name?: string;
    customer_email?: string;
    account_type?: string;
    mode_restriction?: SOPModeRestriction | null;
    discount_percent?: number | null;
    margin_percent?: number | null;
    rules_text?: string;
    is_active?: boolean;
  }
): Promise<SOP> {
  const response = await authFetch(`${API_BASE}/sops/${id}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  return handleResponse(response);
}

export async function deleteSOP(id: number): Promise<void> {
  const response = await authFetch(`${API_BASE}/sops/${id}`, {
    method: 'DELETE',
  });
  return handleResponse(response);
}
