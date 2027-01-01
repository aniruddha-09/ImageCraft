import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  HiPaintBrush, HiSun, HiMoon, HiArrowsPointingOut,
  HiArrowPath, HiAdjustmentsHorizontal, HiEye
} from 'react-icons/hi2';
import toast from 'react-hot-toast';
import * as api from '../api';

const EDIT_OPS = [
  { op: 'blur', label: 'Blur', hasFactor: true, icon: '🔵' },
  { op: 'sharpen', label: 'Sharpen', hasFactor: true, icon: '🔪' },
  { op: 'brightness', label: 'Brightness', hasFactor: true, icon: '☀️' },
  { op: 'contrast', label: 'Contrast', hasFactor: true, icon: '🎚️' },
  { op: 'saturation', label: 'Saturation', hasFactor: true, icon: '🎨' },
  { op: 'grayscale', label: 'Grayscale', hasFactor: false, icon: '⬛' },
  { op: 'sepia', label: 'Sepia', hasFactor: false, icon: '🟤' },
  { op: 'invert', label: 'Invert', hasFactor: false, icon: '🔄' },
  { op: 'edge_detect', label: 'Edge Detect', hasFactor: false, icon: '📐' },
  { op: 'emboss', label: 'Emboss', hasFactor: false, icon: '🏔️' },
  { op: 'vignette', label: 'Vignette', hasFactor: true, icon: '⭕' },
];

const TRANSFORMS = [
  { op: 'rotate', label: 'Rotate 90°', params: { degrees: 90 } },
  { op: 'flip', label: 'Flip H', params: { direction: 'horizontal' } },
  { op: 'flip', label: 'Flip V', params: { direction: 'vertical' } },
  { op: 'upscale', label: 'Upscale 2×', params: { scale: 2 } },
];

export default function EditorPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [image, setImage] = useState(null);
  const [loading, setLoading] = useState(true);
  const [applying, setApplying] = useState(false);
  const [factor, setFactor] = useState(1.5);
  const [previewUrl, setPreviewUrl] = useState('');

  useEffect(() => {
    (async () => {
      try {
        const { data } = await api.getImage(id);
        setImage(data);
        setPreviewUrl(`/api/files/generated/${data.filename}`);
      } catch { navigate('/gallery'); }
      finally { setLoading(false); }
    })();
  }, [id]);

  const applyEdit = async (operation, params = {}) => {
    setApplying(true);
    try {
      const { data } = await api.editImage(image.id, { operation, params });
      setImage(data);
      setPreviewUrl(`/api/files/generated/${data.filename}`);
      toast.success(`${operation} applied`);
      navigate(`/editor/${data.id}`, { replace: true });
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Edit failed');
    } finally {
      setApplying(false);
    }
  };

  if (loading) return <div className="p-6"><div className="w-full h-96 rounded-xl shimmer" /></div>;
  if (!image) return null;

  return (
    <div className="p-6 max-w-7xl mx-auto">
      <h1 className="text-2xl font-bold mb-6 flex items-center gap-2">
        <HiPaintBrush className="text-primary-500" /> Image Editor
      </h1>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Preview */}
        <div className="lg:col-span-3">
          <div className="card overflow-hidden relative">
            {applying && (
              <div className="absolute inset-0 bg-surface-900/80 flex items-center justify-center z-10">
                <div className="w-10 h-10 border-4 border-primary-500 border-t-transparent rounded-full animate-spin" />
              </div>
            )}
            <img src={previewUrl} alt="Editing" className="w-full object-contain max-h-[600px]" />
          </div>
          <div className="mt-3 flex items-center gap-3 text-sm text-surface-400">
            <span>{image.width}×{image.height}</span>
            <span>•</span>
            <span>{image.provider}</span>
            {image.edit_type && <><span>•</span><span className="text-primary-400">{image.edit_type}</span></>}
          </div>
        </div>

        {/* Tools */}
        <div className="space-y-4">
          {/* Filters */}
          <div className="card p-4">
            <h3 className="text-sm font-medium text-surface-400 mb-3 flex items-center gap-1">
              <HiAdjustmentsHorizontal /> Filters
            </h3>
            <div className="space-y-1">
              {EDIT_OPS.map(({ op, label, hasFactor, icon }) => (
                <button key={op} onClick={() => applyEdit(op, hasFactor ? { factor } : {})}
                        disabled={applying}
                        className="btn-ghost w-full text-left text-sm flex items-center gap-2">
                  <span>{icon}</span> {label}
                </button>
              ))}
            </div>
            <div className="mt-3 pt-3 border-t border-surface-800">
              <label className="text-xs text-surface-500 flex justify-between">
                Intensity <span>{factor}</span>
              </label>
              <input type="range" min={0.1} max={5} step={0.1} value={factor}
                     onChange={(e) => setFactor(+e.target.value)}
                     className="w-full accent-primary-500" />
            </div>
          </div>

          {/* Transforms */}
          <div className="card p-4">
            <h3 className="text-sm font-medium text-surface-400 mb-3 flex items-center gap-1">
              <HiArrowsPointingOut /> Transform
            </h3>
            <div className="space-y-1">
              {TRANSFORMS.map(({ op, label, params }) => (
                <button key={label} onClick={() => applyEdit(op, params)}
                        disabled={applying}
                        className="btn-ghost w-full text-left text-sm">
                  {label}
                </button>
              ))}
            </div>
          </div>

          {/* AI Upscale */}
          <div className="card p-4">
            <h3 className="text-sm font-medium text-surface-400 mb-3">AI Upscale</h3>
            <button onClick={() => {
              api.upscaleImage({ image_id: image.id, method: 'stability', scale: 2 })
                .then(({ data }) => {
                  setImage(data);
                  setPreviewUrl(`/api/files/generated/${data.filename}`);
                  toast.success('AI upscaled!');
                })
                .catch(() => toast.error('AI upscale failed (needs API key)'));
            }} disabled={applying} className="btn-primary w-full text-sm">
              ESRGAN Upscale 2×
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
