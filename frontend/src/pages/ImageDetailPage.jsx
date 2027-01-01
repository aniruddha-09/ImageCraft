import React, { useEffect, useState } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { HiHeart, HiPencilSquare, HiTrash, HiGlobeAlt, HiArrowDownTray, HiClock } from 'react-icons/hi2';
import toast from 'react-hot-toast';
import * as api from '../api';

export default function ImageDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [image, setImage] = useState(null);
  const [history, setHistory] = useState([]);
  const [lineage, setLineage] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const { data } = await api.getImage(id);
        setImage(data);
        const histRes = await api.getEditHistory(id);
        setHistory(histRes.data.history || []);
        const linRes = await api.getImageLineage(id);
        setLineage(linRes.data.lineage || []);
      } catch { toast.error('Image not found'); navigate('/gallery'); }
      finally { setLoading(false); }
    })();
  }, [id]);

  if (loading) return <div className="p-6"><div className="w-full h-96 rounded-xl shimmer" /></div>;
  if (!image) return null;

  const handleFav = async () => {
    const { data } = await api.toggleFavorite(image.id);
    setImage(data);
  };

  const handlePublic = async () => {
    const { data } = await api.togglePublic(image.id);
    setImage(data);
    toast.success(data.is_public ? 'Made public' : 'Made private');
  };

  const handleDelete = async () => {
    if (!confirm('Delete this image?')) return;
    await api.deleteImage(image.id);
    toast.success('Deleted');
    navigate('/gallery');
  };

  return (
    <div className="p-6 max-w-6xl mx-auto">
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Image */}
        <div className="lg:col-span-2">
          <div className="card overflow-hidden">
            <img src={`/api/files/generated/${image.filename}`} alt={image.prompt}
                 className="w-full object-contain max-h-[700px]" />
          </div>

          {/* Lineage */}
          {lineage.length > 1 && (
            <div className="card p-4 mt-4">
              <h3 className="text-sm font-medium text-surface-400 mb-3">Edit Lineage</h3>
              <div className="flex gap-2 overflow-x-auto pb-2">
                {lineage.map((l) => (
                  <Link key={l.id} to={`/image/${l.id}`}
                        className={`shrink-0 w-16 h-16 rounded-lg overflow-hidden border-2 ${
                          l.id === image.id ? 'border-primary-500' : 'border-surface-700'
                        }`}>
                    <img src={`/api/files/thumbnails/${l.thumbnail || l.filename}`}
                         className="w-full h-full object-cover" alt="" />
                  </Link>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Details */}
        <div className="space-y-4">
          <div className="card p-4 space-y-3">
            <h2 className="text-lg font-semibold">{image.title || 'Untitled'}</h2>

            {image.prompt && (
              <div>
                <label className="text-xs text-surface-500 uppercase">Prompt</label>
                <p className="text-sm text-surface-300 mt-1">{image.prompt}</p>
              </div>
            )}
            {image.negative_prompt && (
              <div>
                <label className="text-xs text-surface-500 uppercase">Negative</label>
                <p className="text-sm text-surface-400 mt-1">{image.negative_prompt}</p>
              </div>
            )}

            <div className="grid grid-cols-2 gap-2 text-sm">
              <div className="bg-surface-800 rounded-lg p-2">
                <span className="text-surface-500 text-xs">Provider</span>
                <p className="text-surface-300">{image.provider}</p>
              </div>
              <div className="bg-surface-800 rounded-lg p-2">
                <span className="text-surface-500 text-xs">Size</span>
                <p className="text-surface-300">{image.width}×{image.height}</p>
              </div>
              {image.style_preset && (
                <div className="bg-surface-800 rounded-lg p-2">
                  <span className="text-surface-500 text-xs">Style</span>
                  <p className="text-primary-400">{image.style_preset}</p>
                </div>
              )}
              {image.generation_time > 0 && (
                <div className="bg-surface-800 rounded-lg p-2">
                  <span className="text-surface-500 text-xs">Time</span>
                  <p className="text-surface-300">{image.generation_time.toFixed(1)}s</p>
                </div>
              )}
              {image.seed && (
                <div className="bg-surface-800 rounded-lg p-2 col-span-2">
                  <span className="text-surface-500 text-xs">Seed</span>
                  <p className="text-surface-300 font-mono text-xs">{image.seed}</p>
                </div>
              )}
            </div>

            <div className="text-xs text-surface-500 flex items-center gap-1">
              <HiClock /> {new Date(image.created_at).toLocaleString()}
            </div>
          </div>

          {/* Actions */}
          <div className="card p-4 space-y-2">
            <button onClick={handleFav} className={`btn-ghost w-full text-left flex items-center gap-2 ${image.is_favorite ? 'text-red-400' : ''}`}>
              <HiHeart /> {image.is_favorite ? 'Unfavorite' : 'Favorite'}
            </button>
            <button onClick={handlePublic} className="btn-ghost w-full text-left flex items-center gap-2">
              <HiGlobeAlt /> {image.is_public ? 'Make Private' : 'Make Public'}
            </button>
            <Link to={`/editor/${image.id}`} className="btn-ghost w-full text-left flex items-center gap-2">
              <HiPencilSquare /> Edit Image
            </Link>
            <a href={`/api/files/generated/${image.filename}`} download className="btn-ghost w-full text-left flex items-center gap-2">
              <HiArrowDownTray /> Download
            </a>
            <button onClick={handleDelete} className="btn-ghost w-full text-left flex items-center gap-2 text-red-400">
              <HiTrash /> Delete
            </button>
          </div>

          {/* Edit History */}
          {history.length > 0 && (
            <div className="card p-4">
              <h3 className="text-sm font-medium text-surface-400 mb-3">Edit History</h3>
              <div className="space-y-2">
                {history.map((h) => (
                  <div key={h.id} className="flex items-center justify-between text-sm bg-surface-800 rounded-lg p-2">
                    <span className="text-primary-400">{h.edit_type}</span>
                    <span className="text-surface-500 text-xs">{new Date(h.created_at).toLocaleDateString()}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
