import React from 'react';
import { Link } from 'react-router-dom';
import { HiSparkles, HiArrowRightOnRectangle } from 'react-icons/hi2';
import useStore from '../store/useStore';

export default function Navbar() {
  const { user, logout } = useStore();

  return (
    <nav className="fixed top-0 left-0 right-0 h-16 bg-surface-900 border-b border-surface-800 z-50 flex items-center justify-between px-6">
      <Link to="/" className="flex items-center gap-2 text-xl font-bold">
        <HiSparkles className="text-primary-500 text-2xl" />
        <span className="bg-gradient-to-r from-primary-400 to-primary-600 bg-clip-text text-transparent">
          ImageCraft
        </span>
      </Link>

      <div className="flex items-center gap-4">
        <span className="text-surface-400 text-sm">{user?.username}</span>
        <button onClick={logout} className="btn-ghost flex items-center gap-1 text-sm">
          <HiArrowRightOnRectangle className="text-lg" />
          Logout
        </button>
      </div>
    </nav>
  );
}
