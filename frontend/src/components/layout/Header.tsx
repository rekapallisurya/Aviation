'use client';

import { Bell, Search, User } from 'lucide-react';
import { useState } from 'react';

export default function Header() {
  const [searchOpen, setSearchOpen] = useState(false);

  return (
    <header className="h-16 bg-white border-b border-gray-200 flex items-center justify-between px-6 flex-shrink-0">
      {/* Left — search */}
      <div className="flex items-center gap-4">
        {searchOpen ? (
          <input
            autoFocus
            onBlur={() => setSearchOpen(false)}
            placeholder="Search airlines, regulators, airports…"
            className="w-80 px-3 py-1.5 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-aviation-500"
          />
        ) : (
          <button
            onClick={() => setSearchOpen(true)}
            className="flex items-center gap-2 text-sm text-gray-500 hover:text-gray-700"
          >
            <Search className="h-4 w-4" />
            <span>Search…</span>
            <kbd className="hidden sm:inline px-1.5 py-0.5 text-xs bg-gray-100 rounded">⌘K</kbd>
          </button>
        )}
      </div>

      {/* Right — notifications + user */}
      <div className="flex items-center gap-4">
        <button className="relative p-2 rounded-lg hover:bg-gray-100 text-gray-600">
          <Bell className="h-5 w-5" />
          <span className="absolute top-1 right-1 h-2 w-2 bg-red-500 rounded-full" />
        </button>
        <div className="h-8 w-8 rounded-full bg-aviation-600 flex items-center justify-center text-white text-sm font-medium">
          <User className="h-4 w-4" />
        </div>
      </div>
    </header>
  );
}
