'use client';

import { useQuery } from '@tanstack/react-query';
import DashboardLayout from '@/components/layout/DashboardLayout';
import StatCard from '@/components/cards/StatCard';
import AlertCard from '@/components/cards/AlertCard';
import NewsCard from '@/components/cards/NewsCard';
import TimeSeriesChart from '@/components/charts/TimeSeriesChart';
import PieChart from '@/components/charts/PieChart';
import BarChart from '@/components/charts/BarChart';
import GlobalFilterBar from '@/components/filters/GlobalFilterBar';
import api from '@/lib/api';
import { Plane, Globe, Shield, DollarSign, Factory, AlertTriangle } from 'lucide-react';

export default function DashboardPage() {
  const { data: summary, isLoading } = useQuery({
    queryKey: ['dashboard-summary'],
    queryFn: () => api.getDashboardSummary(),
  });

  const { data: alerts } = useQuery({
    queryKey: ['alerts'],
    queryFn: () => api.getAlerts({ limit: 5 }),
  });

  const { data: news } = useQuery({
    queryKey: ['news-latest'],
    queryFn: () => api.getNews({ limit: 6 }),
  });

  const { data: sentiment } = useQuery({
    queryKey: ['sentiment'],
    queryFn: () => api.getSentimentSummary(30),
  });

  return (
    <DashboardLayout>
      <div className="space-y-6">
        {/* Title */}
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Aviation Intelligence Dashboard</h1>
          <p className="text-sm text-gray-500 mt-1">
            Real-time global aviation ecosystem overview
          </p>
        </div>

        {/* Filters */}
        <GlobalFilterBar />

        {/* KPI row */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
          <StatCard title="Total Airlines" value={summary?.total_airlines ?? '—'} icon={Plane} />
          <StatCard title="Airports" value={summary?.total_airports ?? '—'} icon={Globe} />
          <StatCard title="Active Flights" value={summary?.active_flights ?? '—'} icon={Plane} change={2.4} />
          <StatCard title="Regulators" value={summary?.total_regulators ?? '—'} icon={Shield} />
          <StatCard title="Avg Revenue ($B)" value={summary?.avg_revenue ? `$${(summary.avg_revenue / 1e9).toFixed(1)}B` : '—'} icon={DollarSign} />
          <StatCard title="Suppliers" value={summary?.total_suppliers ?? '—'} icon={Factory} />
        </div>

        {/* Charts row */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <TimeSeriesChart
            title="Flight Volume Trend"
            data={[
              {
                x: summary?.flight_trend?.dates ?? [],
                y: summary?.flight_trend?.counts ?? [],
                name: 'Flights',
              },
            ]}
            yTitle="Flights"
          />
          <PieChart
            title="Airlines by Segment"
            labels={summary?.segment_distribution?.labels ?? ['Full-Service', 'Low-Cost', 'Cargo', 'Regional']}
            values={summary?.segment_distribution?.values ?? [35, 30, 20, 15]}
          />
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <BarChart
            title="Policies by Regulator"
            data={[
              {
                x: summary?.policy_by_regulator?.regulators ?? [],
                y: summary?.policy_by_regulator?.counts ?? [],
              },
            ]}
            yTitle="Policies"
          />
          <div className="bg-white rounded-xl border border-gray-100 p-4">
            <h3 className="text-sm font-semibold text-gray-700 mb-3">Sentiment Overview (30d)</h3>
            <div className="space-y-3">
              {sentiment ? (
                <>
                  <div className="flex justify-between text-sm">
                    <span className="text-green-600 font-medium">Positive</span>
                    <span>{sentiment.positive ?? 0}%</span>
                  </div>
                  <div className="w-full bg-gray-100 rounded-full h-2">
                    <div className="bg-green-500 h-2 rounded-full" style={{ width: `${sentiment.positive ?? 40}%` }} />
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-500 font-medium">Neutral</span>
                    <span>{sentiment.neutral ?? 0}%</span>
                  </div>
                  <div className="w-full bg-gray-100 rounded-full h-2">
                    <div className="bg-gray-400 h-2 rounded-full" style={{ width: `${sentiment.neutral ?? 35}%` }} />
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-red-600 font-medium">Negative</span>
                    <span>{sentiment.negative ?? 0}%</span>
                  </div>
                  <div className="w-full bg-gray-100 rounded-full h-2">
                    <div className="bg-red-500 h-2 rounded-full" style={{ width: `${sentiment.negative ?? 25}%` }} />
                  </div>
                </>
              ) : (
                <p className="text-sm text-gray-400">Loading sentiment data…</p>
              )}
            </div>
          </div>
        </div>

        {/* Alerts + News */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div>
            <h3 className="text-sm font-semibold text-gray-700 mb-3 flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-yellow-500" />
              Recent Alerts
            </h3>
            <div className="space-y-3">
              {(alerts?.items ?? []).slice(0, 5).map((a: any) => (
                <AlertCard
                  key={a.id}
                  severity={a.severity}
                  title={a.title}
                  message={a.message}
                  timestamp={a.created_at}
                />
              ))}
              {(!alerts?.items || alerts.items.length === 0) && (
                <p className="text-sm text-gray-400">No recent alerts</p>
              )}
            </div>
          </div>
          <div>
            <h3 className="text-sm font-semibold text-gray-700 mb-3">Latest Aviation News</h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {(news?.items ?? []).slice(0, 6).map((n: any) => (
                <NewsCard
                  key={n.id}
                  title={n.title}
                  summary={n.summary || n.content?.substring(0, 120) || ''}
                  source={n.source}
                  date={n.published_date}
                  sentiment={n.sentiment_score}
                />
              ))}
            </div>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
