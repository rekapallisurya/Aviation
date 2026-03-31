'use client';

import { useQuery } from '@tanstack/react-query';
import DashboardLayout from '@/components/layout/DashboardLayout';
import StatCard from '@/components/cards/StatCard';
import BarChart from '@/components/charts/BarChart';
import TimeSeriesChart from '@/components/charts/TimeSeriesChart';
import NewsCard from '@/components/cards/NewsCard';
import AlertCard from '@/components/cards/AlertCard';
import api from '@/lib/api';
import { useState } from 'react';
import { Shield, FileText, Newspaper, AlertTriangle } from 'lucide-react';

export default function RegulatorsPage() {
  const [selectedRegulator, setSelectedRegulator] = useState<string | null>(null);

  const { data: regulators } = useQuery({
    queryKey: ['regulators'],
    queryFn: () => api.getRegulators(),
  });

  const { data: policyStats } = useQuery({
    queryKey: ['policy-stats'],
    queryFn: () => api.getPolicyStats(),
  });

  const { data: policies } = useQuery({
    queryKey: ['policies', selectedRegulator],
    queryFn: () => api.getPolicies({ regulator_id: selectedRegulator, limit: 20 }),
    enabled: !!selectedRegulator,
  });

  const { data: news } = useQuery({
    queryKey: ['reg-news'],
    queryFn: () => api.getNews({ limit: 8 }),
  });

  const { data: alerts } = useQuery({
    queryKey: ['reg-alerts'],
    queryFn: () => api.getAlerts({ limit: 5 }),
  });

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Regulatory Intelligence</h1>
          <p className="text-sm text-gray-500 mt-1">
            Track policies, directives, and alerts from FAA, DGCA, EASA, and more
          </p>
        </div>

        {/* KPI */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard title="Regulators Tracked" value={regulators?.length ?? '—'} icon={Shield} />
          <StatCard title="Active Policies" value={policyStats?.total_policies ?? '—'} icon={FileText} />
          <StatCard title="News This Week" value={news?.total ?? '—'} icon={Newspaper} />
          <StatCard title="Open Alerts" value={alerts?.total ?? '—'} icon={AlertTriangle} />
        </div>

        {/* Regulator selector cards */}
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
          {(regulators ?? []).map((reg: any) => (
            <button
              key={reg.id}
              onClick={() => setSelectedRegulator(reg.id)}
              className={`p-4 rounded-xl border text-left transition-all ${
                selectedRegulator === reg.id
                  ? 'border-aviation-500 bg-aviation-50 shadow-sm'
                  : 'border-gray-100 bg-white hover:border-aviation-200'
              }`}
            >
              <p className="font-bold text-sm text-gray-900">{reg.code}</p>
              <p className="text-xs text-gray-500 mt-0.5 line-clamp-1">{reg.name}</p>
              <p className="text-xs text-gray-400 mt-0.5">{reg.country_name}</p>
            </button>
          ))}
        </div>

        {/* Chart — policies by regulator */}
        {policyStats && (
          <BarChart
            title="Policies by Regulator"
            data={[
              {
                x: policyStats.stats?.map((s: any) => s.regulator_code) ?? [],
                y: policyStats.stats?.map((s: any) => s.policy_count) ?? [],
              },
            ]}
            yTitle="Policies"
          />
        )}

        {/* Policies for selected regulator */}
        {selectedRegulator && policies && (
          <div className="bg-white rounded-xl border border-gray-100 p-5">
            <h3 className="text-sm font-semibold text-gray-700 mb-3">Policies</h3>
            <div className="space-y-3">
              {(policies.items ?? []).map((p: any) => (
                <div key={p.id} className="flex items-start gap-3 pb-3 border-b border-gray-50 last:border-0">
                  <FileText className="h-4 w-4 text-aviation-500 mt-0.5 flex-shrink-0" />
                  <div>
                    <p className="text-sm font-medium text-gray-800">{p.title}</p>
                    <p className="text-xs text-gray-500 mt-0.5 line-clamp-2">{p.summary}</p>
                    <div className="flex gap-3 mt-1 text-xs text-gray-400">
                      <span>{p.category}</span>
                      <span>{p.effective_date}</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Alerts + News */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div>
            <h3 className="text-sm font-semibold text-gray-700 mb-3">Regulatory Alerts</h3>
            <div className="space-y-3">
              {(alerts?.items ?? []).map((a: any) => (
                <AlertCard key={a.id} severity={a.severity} title={a.title} message={a.message} timestamp={a.created_at} />
              ))}
            </div>
          </div>
          <div>
            <h3 className="text-sm font-semibold text-gray-700 mb-3">Aviation News</h3>
            <div className="space-y-3">
              {(news?.items ?? []).map((n: any) => (
                <NewsCard key={n.id} title={n.title} summary={n.summary || ''} source={n.source} date={n.published_date} sentiment={n.sentiment_score} />
              ))}
            </div>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
