'use client';

import { useQuery } from '@tanstack/react-query';
import DashboardLayout from '@/components/layout/DashboardLayout';
import GeoMap from '@/components/maps/GeoMap';
import StatCard from '@/components/cards/StatCard';
import api from '@/lib/api';
import { useState } from 'react';
import { Globe, MapPin, Plane, ArrowRightLeft } from 'lucide-react';

export default function GeoPage() {
  const [selectedAirport, setSelectedAirport] = useState<any>(null);

  const { data: airports } = useQuery({
    queryKey: ['airports-geo'],
    queryFn: () => api.getAirports({ limit: 500 }),
  });

  const { data: flightStats } = useQuery({
    queryKey: ['flight-stats'],
    queryFn: () => api.getFlightStats(),
  });

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Geospatial Intelligence</h1>
          <p className="text-sm text-gray-500 mt-1">
            Interactive global map — airports, routes, and traffic patterns
          </p>
        </div>

        {/* KPI */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard title="Airports" value={airports?.total ?? '—'} icon={MapPin} />
          <StatCard title="Active Flights" value={flightStats?.active ?? '—'} icon={Plane} />
          <StatCard title="Routes" value={flightStats?.total_routes ?? '—'} icon={ArrowRightLeft} />
          <StatCard title="Countries" value={flightStats?.countries ?? '—'} icon={Globe} />
        </div>

        {/* Map */}
        <GeoMap
          airports={(airports?.items ?? []).map((a: any) => ({
            id: a.id,
            icao_code: a.icao_code,
            name: a.name,
            latitude: a.latitude,
            longitude: a.longitude,
            country: a.country_name,
          }))}
          height="600px"
          onAirportClick={setSelectedAirport}
        />

        {/* Airport detail panel */}
        {selectedAirport && (
          <div className="bg-white rounded-xl border border-gray-100 p-5">
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2 bg-aviation-50 rounded-lg">
                <MapPin className="h-5 w-5 text-aviation-600" />
              </div>
              <div>
                <h3 className="text-lg font-bold text-gray-900">{selectedAirport.name}</h3>
                <p className="text-sm text-gray-500">
                  {selectedAirport.icao_code} · {selectedAirport.country}
                </p>
              </div>
              <button
                onClick={() => setSelectedAirport(null)}
                className="ml-auto text-gray-400 hover:text-gray-600"
              >
                &times;
              </button>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-sm">
              <div>
                <p className="text-gray-500">Latitude</p>
                <p className="font-medium">{selectedAirport.latitude?.toFixed(4)}</p>
              </div>
              <div>
                <p className="text-gray-500">Longitude</p>
                <p className="font-medium">{selectedAirport.longitude?.toFixed(4)}</p>
              </div>
              <div>
                <p className="text-gray-500">Country</p>
                <p className="font-medium">{selectedAirport.country || '—'}</p>
              </div>
              <div>
                <p className="text-gray-500">ICAO Code</p>
                <p className="font-medium font-mono">{selectedAirport.icao_code}</p>
              </div>
            </div>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
