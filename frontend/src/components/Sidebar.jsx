import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  HiSparkles, HiPhoto, HiPaintBrush, HiRectangleStack,
  HiBookmark, HiChartBar
} from 'react-icons/hi2';

const links = [
  { to: '/', icon: HiSparkles, label: 'Generate' },
  { to: '/gallery', icon: HiPhoto, label: 'Gallery' },
  { to: '/collections', icon: HiRectangleStack, label: 'Collections' },
  { to: '/templates', icon: HiBookmark, label: 'Templates' },
  { to: '/stats', icon: HiChartBar, label: 'Stats' },
];

export default function Sidebar() {
  return (
    <aside className="fixed left-0 top-16 bottom-0 w-64 bg-surface-900 border-r border-surface-800 p-4 z-40">
      <nav className="space-y-1">
        {links.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                isActive
                  ? 'bg-primary-600/20 text-primary-400'
                  : 'text-surface-400 hover:text-white hover:bg-surface-800'
              }`
            }
          >
            <Icon className="text-lg" />
            {label}
          </NavLink>
        ))}
      </nav>
    </aside>
  );
}
