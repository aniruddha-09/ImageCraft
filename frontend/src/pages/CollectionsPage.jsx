import React, { useEffect, useState } from 'react';
import { HiRectangleStack, HiPlus, HiTrash } from 'react-icons/hi2';
import toast from 'react-hot-toast';
import useStore from '../store/useStore';
import * as api from '../api';

export default function CollectionsPage() {
  const { collections, fetchCollections } = useStore();
  const [showCreate, setShowCreate] = useState(false);
  const [name, setName] = useState('');
  const [desc, setDesc] = useState('');
  const [selected, setSelected] = useState(null);
  const [detail, setDetail] = useState(null);

  useEffect(() => { fetchCollections(); }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    if (!name.trim()) return;
    await api.createCollection({ name, description: desc });
    setName(''); setDesc(''); setShowCreate(false);
    fetchCollections();
    toast.success('Collection created');
  };

  const handleSelect = async (col) => {
    setSelected(col.id);
    const { data } = await api.getCollection(col.id);
    setDetail(data);
  };

  const handleDeleteCol = async (id) => {
    if (!confirm('Delete this collection?')) return;
    await api.deleteCollection(id);
    setSelected(null); setDetail(null);
    fetchCollections();
    toast.success('Deleted');
  };

  return (
    <div className="p-6 max-w-6xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <HiRectangleStack className="text-primary-500" /> Collections
        </h1>
        <button onClick={() => setShowCreate(!showCreate)} className="btn-primary flex items-center gap-1 text-sm">
          <HiPlus /> New
        </button>
      </div>

      {showCreate && (
        <form onSubmit={handleCreate} className="card p-4 mb-6 flex gap-3 items-end">
          <div className="flex-1">
            <input className="input-field" placeholder="Collection name" value={name}
                   onChange={(e) => setName(e.target.value)} required />
          </div>
          <div className="flex-1">
            <input className="input-field" placeholder="Description (optional)" value={desc}
                   onChange={(e) => setDesc(e.target.value)} />
          </div>
          <button type="submit" className="btn-primary">Create</button>
        </form>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* List */}
        <div className="space-y-2">
          {collections.length > 0 ? collections.map((col) => (
            <button key={col.id} onClick={() => handleSelect(col)}
                    className={`w-full text-left card p-4 transition-colors ${
                      selected === col.id ? 'border-primary-500' : 'hover:border-surface-600'
                    }`}>
              <div className="flex items-center justify-between">
                <h3 className="font-medium">{col.name}</h3>
                <span className="text-xs text-surface-500">{col.image_count} images</span>
              </div>
              {col.description && <p className="text-sm text-surface-400 mt-1">{col.description}</p>}
            </button>
          )) : (
            <p className="text-surface-400 text-center py-8">No collections yet</p>
          )}
        </div>

        {/* Detail */}
        <div className="lg:col-span-2">
          {detail ? (
            <div className="card p-4">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-lg font-semibold">{detail.name}</h2>
                <button onClick={() => handleDeleteCol(detail.id)} className="btn-ghost text-red-400">
                  <HiTrash />
                </button>
              </div>
              {detail.images?.length > 0 ? (
                <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
                  {detail.images.map((img) => (
                    <div key={img.id} className="aspect-square rounded-lg overflow-hidden bg-surface-800">
                      <img src={`/api/files/thumbnails/${img.thumbnail || img.filename}`}
                           className="w-full h-full object-cover" alt="" />
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-surface-400 text-center py-8">No images in this collection</p>
              )}
            </div>
          ) : (
            <div className="card p-8 text-center text-surface-400">
              <HiRectangleStack className="text-5xl mx-auto mb-3 text-surface-700" />
              <p>Select a collection to view</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
