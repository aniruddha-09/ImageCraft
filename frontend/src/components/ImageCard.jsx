import React from 'react';
import { Link } from 'react-router-dom';
import { HiHeart, HiPencilSquare } from 'react-icons/hi2';
import * as api from '../api';
import toast from 'react-hot-toast';

export default function ImageCard({ image, onUpdate }) {
  const thumbUrl = image.thumbnail
    ? `/api/files/thumbnails/${image.thumbnail}`
    : `/api/files/generated/${image.filename}`;

  const handleFav = async (e) => {
    e.preventDefault();
    e.stopPropagation();
    try {
      await api.toggleFavorite(image.id);
      onUpdate?.();
    } catch {
      toast.error('Failed to update favorite');
    }
  };

  return (
    <Link to={`/image/${image.id}`} className="group card overflow-hidden hover:border-surface-600 transition-colors">
      <div className="relative aspect-square bg-surface-800">
        <img src={thumbUrl} alt={image.title || image.prompt || 'Generated image'}
             className="w-full h-full object-cover" loading="lazy" />
        <div className="absolute inset-0 bg-gradient-to-t from-black/60 via-transparent to-transparent
                        opacity-0 group-hover:opacity-100 transition-opacity" />
        <div className="absolute bottom-0 left-0 right-0 p-3 opacity-0 group-hover:opacity-100 transition-opacity">
          <div className="flex items-center justify-between">
            <span className="text-xs text-surface-300 truncate max-w-[70%]">
              {image.prompt?.slice(0, 50) || image.title || 'Untitled'}
            </span>
            <div className="flex gap-1">
              <button onClick={handleFav}
                      className={`p-1.5 rounded-lg ${image.is_favorite ? 'text-red-400' : 'text-surface-300 hover:text-red-400'}`}>
                <HiHeart className="text-sm" />
              </button>
              <Link to={`/editor/${image.id}`} onClick={(e) => e.stopPropagation()}
                    className="p-1.5 rounded-lg text-surface-300 hover:text-primary-400">
                <HiPencilSquare className="text-sm" />
              </Link>
            </div>
          </div>
        </div>
      </div>
      {image.style_preset && (
        <div className="px-3 py-1.5">
          <span className="text-xs text-primary-400 bg-primary-400/10 px-2 py-0.5 rounded-full">
            {image.style_preset}
          </span>
        </div>
      )}
    </Link>
  );
}
