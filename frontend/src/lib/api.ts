/**
 * API client library — Axios-based, typed HTTP client for the gateway.
 */
import axios, { AxiosInstance } from 'axios';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || '/api/v1';

class ApiClient {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE,
      timeout: 30000,
      headers: { 'Content-Type': 'application/json' },
    });

    // Attach auth token
    this.client.interceptors.request.use((config) => {
      const token = typeof window !== 'undefined' ? localStorage.getItem('access_token') : null;
      if (token) {
        config.headers.Authorization = `Bearer ${token}`;
      }
      return config;
    });

    // Handle 401
    this.client.interceptors.response.use(
      (r) => r,
      (error) => {
        if (error.response?.status === 401 && typeof window !== 'undefined') {
          localStorage.removeItem('access_token');
          if (!window.location.pathname.startsWith('/login')) {
            window.location.href = '/login';
          }
        }
        return Promise.reject(error);
      }
    );
  }

  // ── Auth ──
  async login(email: string, password: string) {
    const { data } = await this.client.post('/auth/login', { email, password });
    if (typeof window !== 'undefined') {
      localStorage.setItem('access_token', data.access_token);
    }
    return data;
  }

  async register(email: string, password: string, fullName?: string) {
    const { data } = await this.client.post('/auth/register', { email, password, full_name: fullName });
    return data;
  }

  // ── Dashboard ──
  async getDashboardSummary() {
    const { data } = await this.client.get('/dashboard/summary');
    return data;
  }

  // ── Airlines ──
  async getAirlines(params?: Record<string, any>) {
    const { data } = await this.client.get('/flights/airlines/', { params });
    return data;
  }

  async getAirline(id: string) {
    const { data } = await this.client.get(`/flights/airlines/${id}`);
    return data;
  }

  // ── Flights ──
  async getFlights(params?: Record<string, any>) {
    const { data } = await this.client.get('/flights/', { params });
    return data;
  }

  async getFlightStats(params?: Record<string, any>) {
    const { data } = await this.client.get('/flights/stats/summary', { params });
    return data;
  }

  // ── Airports ──
  async getAirports(params?: Record<string, any>) {
    const { data } = await this.client.get('/flights/airports/', { params });
    return data;
  }

  // ── Regulators ──
  async getRegulators() {
    const { data } = await this.client.get('/regulators/');
    return data;
  }

  async getRegulatorByCode(code: string) {
    const { data } = await this.client.get(`/regulators/code/${code}`);
    return data;
  }

  // ── Policies ──
  async getPolicies(params?: Record<string, any>) {
    const { data } = await this.client.get('/regulators/policies/', { params });
    return data;
  }

  async getPolicyStats() {
    const { data } = await this.client.get('/regulators/policies/stats/by-regulator');
    return data;
  }

  // ── News ──
  async getNews(params?: Record<string, any>) {
    const { data } = await this.client.get('/regulators/news/', { params });
    return data;
  }

  // ── Financials ──
  async getFinancials(params?: Record<string, any>) {
    const { data } = await this.client.get('/financials/', { params });
    return data;
  }

  async getAirlineFinancialSummary(airlineId: string) {
    const { data } = await this.client.get(`/financials/airline/${airlineId}/summary`);
    return data;
  }

  async getAirlineRiskScore(airlineId: string) {
    const { data } = await this.client.get(`/financials/airline/${airlineId}/risk-score`);
    return data;
  }

  async getMarketOverview(params?: Record<string, any>) {
    const { data } = await this.client.get('/financials/market/overview', { params });
    return data;
  }

  // ── Suppliers ──
  async getSuppliers(params?: Record<string, any>) {
    const { data } = await this.client.get('/suppliers/', { params });
    return data;
  }

  async getSupplierEcosystem() {
    const { data } = await this.client.get('/suppliers/ecosystem/overview');
    return data;
  }

  async getSpareParts(params?: Record<string, any>) {
    const { data } = await this.client.get('/suppliers/parts/', { params });
    return data;
  }

  async getMROEvents(params?: Record<string, any>) {
    const { data } = await this.client.get('/suppliers/mro-events/', { params });
    return data;
  }

  // ── AI ──
  async askAI(question: string) {
    const { data } = await this.client.post('/ai/ask', { question });
    return data;
  }

  async getForecast(params: { airline_id?: string; metric?: string; periods?: number }) {
    const { data } = await this.client.post('/ai/forecast', params);
    return data;
  }

  async getSentimentSummary(days?: number) {
    const { data } = await this.client.get('/ai/sentiment/summary', { params: { days } });
    return data;
  }

  async getAnomalies() {
    const { data } = await this.client.get('/ai/anomalies/');
    return data;
  }

  // ── Alerts ──
  async getAlerts(params?: Record<string, any>) {
    const { data } = await this.client.get('/regulators/alerts/', { params });
    return data;
  }
}

export const api = new ApiClient();
export default api;
