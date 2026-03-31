'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import {
  LayoutDashboard, Plane, Shield, DollarSign, Factory, Globe, BrainCircuit, Bell,
  ChevronLeft,
} from 'lucide-react';
import { useState } from 'react';

const NAV = [
  { href: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { href: '/airlines', label: 'Airlines', icon: Plane },
  { href: '/regulators', label: 'Regulators', icon: Shield },
  { href: '/financials', label: 'Financials', icon: DollarSign },
  { href: '/suppliers', label: 'Suppliers', icon: Factory },
  { href: '/geo', label: 'Geo Map', icon: Globe },
];

export default function Sidebar() {
  const pathname = usePathname();
  const [collapsed, setCollapsed] = useState(false);

  return (
    <aside
      className={`flex flex-col bg-aviation-950 text-white transition-all duration-200 ${
        collapsed ? 'w-16' : 'w-60'
      }`}
    >
      {/* Logo */}
      <div className="flex items-center justify-between px-4 h-16 border-b border-aviation-800">
        {!collapsed && (
          <span className="text-lg font-bold tracking-tight">
            Aviation<span className="text-aviation-400">Intel</span>
          </span>
        )}
        <button
          onClick={() => setCollapsed((c) => !c)}
          className="p-1 rounded hover:bg-aviation-800"
        >
          <ChevronLeft
            className={`h-5 w-5 transition-transform ${collapsed ? 'rotate-180' : ''}`}
          />
        </button>
      </div>

      {/* Nav links */}
      <nav className="flex-1 py-4 space-y-1 overflow-y-auto">
        {NAV.map(({ href, label, icon: Icon }) => {
          const active = pathname?.startsWith(href);
          return (
            <Link
              key={href}
              href={href}
              className={`flex items-center gap-3 px-4 py-2.5 text-sm font-medium transition-colors ${
                active
                  ? 'bg-aviation-800 text-white border-r-2 border-aviation-400'
                  : 'text-aviation-300 hover:bg-aviation-900 hover:text-white'
              }`}
            >
              <Icon className="h-5 w-5 flex-shrink-0" />
              {!collapsed && <span>{label}</span>}
            </Link>
          );
        })}
      </nav>

      {/* Footer */}
      <div className="p-4 border-t border-aviation-800 text-xs text-aviation-500">
        {!collapsed && <p>&copy; {new Date().getFullYear()} AviationIntel</p>}
      </div>
    </aside>
  );
}
