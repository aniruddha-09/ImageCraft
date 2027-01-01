import React, { useEffect, useState } from 'react';
import { HiPhoto, HiMagnifyingGlass, HiFunnel, HiTrash, HiHeart } from 'react-icons/hi2';
import Masonry from 'react-masonry-css';
import toast from 'react-hot-toast';
import useStore from '../store/useStore';
import ImageCard from '../components/ImageCard';
import * as api from '../api';

const breakpoints = { default: 4, 1280: 3, 1024: 2, 640: 1 };

export default function GalleryPage() {
  const { images, galleryMeta, galleryLoading, fetchGallery, selectedImages, clearSelection } = useStore();
  const [search, setSearch] = useState('');
  const [sortBy, setSortBy] = useState('created_at');
  const [favOnly, setFavOnly] = useState(false);
  const [page, setPage] = useState(1);

  const load = () => fetchGallery({ page, sort_by: sortBy, search: search || undefined, favorites_only: favOnly || undefined });

  useEffect(() => { load(); }, [page, sortBy, favOnly]);

  const handleSearch = (e) => {
    e.preventDefault();
    setPage(1);
    load();
  };

  const handleBatchDelete = async () => {
    if (!selectedImages.length) return;
    try {
      await api.batchDelete(selectedImages);
      clearSelection();
      load();
      toast.success('Deleted');
    } catch { toast.error('Delete failed'); }
  };

  const handleBatchFav = async () => {
    if (!selectedImages.length) return;
    try {
      await api.batchFavorite(selectedImages, true);
      clearSelection();
      load();
      toast.success('Favorited');
    } catch { toast.error('Failed'); }
  };

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <HiPhoto className="text-primary-500" /> Gallery
          <span className="text-surface-500 text-base font-normal ml-2">{galleryMeta.total} images</span>
        </h1>

        {selectedImages.length > 0 && (
          <div className="flex items-center gap-2">
            <span className="text-sm text-surface-400">{selectedImages.length} selected</span>
            <button onClick={handleBatchFav} className="btn-ghost text-sm"><HiHeart /></button>
            <button onClick={handleBatchDelete} className="btn-ghost text-sm text-red-400"><HiTrash /></button>
            <button onClick={clearSelection} className="btn-ghost text-sm">Clear</button>
          </div>
        )}
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-3 mb-6">
        <form onSubmit={handleSearch} className="flex-1 min-w-[200px]">
          <div className="relative">
            <HiMagnifyingGlass className="absolute left-3 top-1/2 -translate-y-1/2 text-surface-400" />
            <input className="input-field pl-10" placeholder="Search prompts, titles, tags…"
                   value={search} onChange={(e) => setSearch(e.target.value)} />
          </div>
        </form>
        <select className="input-field w-auto" value={sortBy} onChange={(e) => setSortBy(e.target.value)}>
          <option value="created_at">Newest</option>
          <option value="title">Title</option>
          <option value="file_size">Size</option>
        </select>
        <button onClick={() => setFavOnly(!favOnly)}
                className={`btn-ghost flex items-center gap-1 ${favOnly ? 'text-red-400' : ''}`}>
          <HiHeart /> {favOnly ? 'All' : 'Favorites'}
        </button>
      </div>

      {/* Grid */}
      {galleryLoading ? (
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
          {[...Array(8)].map((_, i) => (
            <div key={i} className="aspect-square rounded-xl shimmer" />
          ))}
        </div>
      ) : images.length > 0 ? (
        <Masonry breakpointCols={breakpoints} className="flex -ml-4 w-auto"
                 columnClassName="pl-4 bg-clip-padding">
          {images.map((img) => (
            <div key={img.id} className="mb-4">
              <ImageCard image={img} onUpdate={load} />
            </div>
          ))}
        </Masonry>
      ) : (
        <div className="text-center py-20">
          <HiPhoto className="text-6xl text-surface-700 mx-auto mb-4" />
          <p className="text-surface-400">No images yet. Start generating!</p>
        </div>
      )}

      {/* Pagination */}
      {galleryMeta.total_pages > 1 && (
        <div className="flex justify-center gap-2 mt-8">
          {Array.from({ length: galleryMeta.total_pages }, (_, i) => (
            <button key={i + 1} onClick={() => setPage(i + 1)}
                    className={`w-10 h-10 rounded-lg text-sm ${
                      page === i + 1 ? 'bg-primary-600 text-white' : 'bg-surface-800 text-surface-400 hover:bg-surface-700'
                    }`}>
              {i + 1}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
