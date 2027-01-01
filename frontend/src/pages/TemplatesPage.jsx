import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { HiBookmark, HiPlus, HiTrash, HiPlayCircle } from 'react-icons/hi2';
import toast from 'react-hot-toast';
import useStore from '../store/useStore';
import * as api from '../api';

export default function TemplatesPage() {
  const navigate = useNavigate();
  const { templates, fetchTemplates } = useStore();
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({ name: '', prompt: '', negative_prompt: '', style_preset: '', width: 1024, height: 1024, steps: 30, guidance_scale: 7.5 });

  useEffect(() => { fetchTemplates(); }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    await api.saveTemplate(form);
    setShowCreate(false);
    setForm({ name: '', prompt: '', negative_prompt: '', style_preset: '', width: 1024, height: 1024, steps: 30, guidance_scale: 7.5 });
    fetchTemplates();
    toast.success('Template saved');
  };

  const handleUse = async (id) => {
    await api.useTemplate(id);
    toast.success('Template loaded — redirecting to generate');
    navigate('/');
  };

  const handleDelete = async (id) => {
    await api.deleteTemplate(id);
    fetchTemplates();
    toast.success('Template deleted');
  };

  return (
    <div className="p-6 max-w-5xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <HiBookmark className="text-primary-500" /> Prompt Templates
        </h1>
        <button onClick={() => setShowCreate(!showCreate)} className="btn-primary flex items-center gap-1 text-sm">
          <HiPlus /> New Template
        </button>
      </div>

      {showCreate && (
        <form onSubmit={handleCreate} className="card p-4 mb-6 space-y-3">
          <input className="input-field" placeholder="Template name" required
                 value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          <textarea className="input-field min-h-[80px]" placeholder="Prompt" required
                    value={form.prompt} onChange={(e) => setForm({ ...form, prompt: e.target.value })} />
          <textarea className="input-field min-h-[50px] text-sm" placeholder="Negative prompt (optional)"
                    value={form.negative_prompt} onChange={(e) => setForm({ ...form, negative_prompt: e.target.value })} />
          <div className="flex gap-3">
            <button type="submit" className="btn-primary">Save</button>
            <button type="button" onClick={() => setShowCreate(false)} className="btn-secondary">Cancel</button>
          </div>
        </form>
      )}

      {templates.length > 0 ? (
        <div className="space-y-3">
          {templates.map((t) => (
            <div key={t.id} className="card p-4 flex items-start justify-between">
              <div className="flex-1">
                <div className="flex items-center gap-3">
                  <h3 className="font-medium">{t.name}</h3>
                  {t.use_count > 0 && <span className="text-xs text-surface-500">Used {t.use_count}×</span>}
                </div>
                <p className="text-sm text-surface-400 mt-1 line-clamp-2">{t.prompt}</p>
                {t.style_preset && <span className="text-xs text-primary-400 mt-1 inline-block">{t.style_preset}</span>}
              </div>
              <div className="flex gap-1 ml-4">
                <button onClick={() => handleUse(t.id)} className="btn-ghost text-primary-400" title="Use template">
                  <HiPlayCircle className="text-lg" />
                </button>
                <button onClick={() => handleDelete(t.id)} className="btn-ghost text-red-400" title="Delete">
                  <HiTrash />
                </button>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="text-center py-16">
          <HiBookmark className="text-6xl text-surface-700 mx-auto mb-4" />
          <p className="text-surface-400">Save your favorite prompts as templates</p>
        </div>
      )}
    </div>
  );
}
