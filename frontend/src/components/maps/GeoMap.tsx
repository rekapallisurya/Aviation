'use client';

import { useEffect, useRef, useState } from 'react';
import maplibregl from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';

interface Airport {
  id: string;
  icao_code: string;
  name: string;
  latitude: number;
  longitude: number;
  country?: string;
}

interface Route {
  origin: { lat: number; lng: number };
  destination: { lat: number; lng: number };
  volume?: number;
}

interface GeoMapProps {
  airports?: Airport[];
  routes?: Route[];
  height?: string;
  onAirportClick?: (airport: Airport) => void;
}

export default function GeoMap({ airports = [], routes = [], height = '500px', onAirportClick }: GeoMapProps) {
  const mapContainer = useRef<HTMLDivElement>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    if (!mapContainer.current || mapRef.current) return;

    const map = new maplibregl.Map({
      container: mapContainer.current,
      style: {
        version: 8,
        sources: {
          osm: {
            type: 'raster',
            tiles: ['https://tile.openstreetmap.org/{z}/{x}/{y}.png'],
            tileSize: 256,
            attribution: '&copy; OpenStreetMap',
          },
        },
        layers: [{ id: 'osm', type: 'raster', source: 'osm' }],
      },
      center: [20, 30],
      zoom: 2,
    });

    map.addControl(new maplibregl.NavigationControl(), 'top-right');
    map.on('load', () => setLoaded(true));
    mapRef.current = map;

    return () => { map.remove(); mapRef.current = null; };
  }, []);

  // Airport markers
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !loaded) return;

    // Remove existing
    if (map.getLayer('airports-layer')) map.removeLayer('airports-layer');
    if (map.getSource('airports-source')) map.removeSource('airports-source');

    if (airports.length === 0) return;

    map.addSource('airports-source', {
      type: 'geojson',
      data: {
        type: 'FeatureCollection',
        features: airports.map((a) => ({
          type: 'Feature' as const,
          geometry: { type: 'Point' as const, coordinates: [a.longitude, a.latitude] },
          properties: { id: a.id, name: a.name, icao: a.icao_code, country: a.country || '' },
        })),
      },
    });

    map.addLayer({
      id: 'airports-layer',
      type: 'circle',
      source: 'airports-source',
      paint: {
        'circle-radius': 5,
        'circle-color': '#0e7490',
        'circle-stroke-width': 1,
        'circle-stroke-color': '#fff',
      },
    });

    map.on('click', 'airports-layer', (e) => {
      const f = e.features?.[0];
      if (f && onAirportClick) {
        const p = f.properties;
        onAirportClick({
          id: p.id,
          icao_code: p.icao,
          name: p.name,
          latitude: (f.geometry as any).coordinates[1],
          longitude: (f.geometry as any).coordinates[0],
          country: p.country,
        });
      }
    });

    map.on('mouseenter', 'airports-layer', () => { map.getCanvas().style.cursor = 'pointer'; });
    map.on('mouseleave', 'airports-layer', () => { map.getCanvas().style.cursor = ''; });
  }, [airports, loaded, onAirportClick]);

  // Route arcs
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !loaded) return;

    if (map.getLayer('routes-layer')) map.removeLayer('routes-layer');
    if (map.getSource('routes-source')) map.removeSource('routes-source');

    if (routes.length === 0) return;

    map.addSource('routes-source', {
      type: 'geojson',
      data: {
        type: 'FeatureCollection',
        features: routes.map((r) => ({
          type: 'Feature' as const,
          geometry: {
            type: 'LineString' as const,
            coordinates: [
              [r.origin.lng, r.origin.lat],
              [r.destination.lng, r.destination.lat],
            ],
          },
          properties: { volume: r.volume || 1 },
        })),
      },
    });

    map.addLayer({
      id: 'routes-layer',
      type: 'line',
      source: 'routes-source',
      paint: {
        'line-color': '#06b6d4',
        'line-width': 1.5,
        'line-opacity': 0.6,
      },
    });
  }, [routes, loaded]);

  return (
    <div className="rounded-xl overflow-hidden border border-gray-100 shadow-sm">
      <div ref={mapContainer} style={{ height, width: '100%' }} />
    </div>
  );
}
