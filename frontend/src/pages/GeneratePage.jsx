import React, { useState, useEffect } from 'react';
import { HiSparkles, HiArrowPath, HiLightBulb } from 'react-icons/hi2';
import toast from 'react-hot-toast';
import useStore from '../store/useStore';
import * as api from '../api';

const PROVIDERS = [
  { value: 'openai', label: 'OpenAI (DALL-E)', models: ['dall-e-3', 'dall-e-2'] },
  { value: 'stability', label: 'Stability AI (SDXL)', models: ['stable-diffusion-xl'] },
  { value: 'replicate', label: 'Replicate', models: ['stability-ai/sdxl'] },
];

const SIZES = [
  { label: '512×512', w: 512, h: 512 },
  { label: '768×768', w: 768, h: 768 },
  { label: '1024×1024', w: 1024, h: 1024 },
  { label: '1024×1792', w: 1024, h: 1792 },
  { label: '1792×1024', w: 1792, h: 1024 },
];

export default function GeneratePage() {
  const { styles, fetchStyles, generating, generatedImages, generate } = useStore();
  const [prompt, setPrompt] = useState('');
  const [negPrompt, setNegPrompt] = useState('');
  const [provider, setProvider] = useState('openai');
  const [model, setModel] = useState('dall-e-3');
  const [size, setSize] = useState({ w: 1024, h: 1024 });
  const [steps, setSteps] = useState(30);
  const [guidance, setGuidance] = useState(7.5);
  const [count, setCount] = useState(1);
  const [style, setStyle] = useState('');
  const [showAdvanced, setShowAdvanced] = useState(false);

  useEffect(() => { fetchStyles(); }, []);

  const handleGenerate = async () => {
    if (!prompt.trim()) return toast.error('Enter a prompt');
    try {
      await generate({
        prompt, negative_prompt: negPrompt, provider, model,
        width: size.w, height: size.h, steps, guidance_scale: guidance,
        num_images: count, style_preset: style || undefined,
      });
      toast.success('Images generated!');
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Generation failed');
    }
  };

  const handleEnhance = async () => {
    if (!prompt.trim()) return;
    try {
      const { data } = await api.enhancePrompt({ prompt, style: style || undefined, negative_prompt: negPrompt });
      setPrompt(data.enhanced);
      if (data.negative_prompt) setNegPrompt(data.negative_prompt);
      toast.success('Prompt enhanced!');
    } catch { toast.error('Enhancement failed'); }
  };

  const currentModels = PROVIDERS.find((p) => p.value === provider)?.models || [];

  return (
    <div className="p-6 max-w-7xl mx-auto">
      <h1 className="text-2xl font-bold mb-6 flex items-center gap-2">
        <HiSparkles className="text-primary-500" /> Generate Images
      </h1>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Controls */}
        <div className="lg:col-span-1 space-y-4">
          <div className="card p-4 space-y-4">
            {/* Prompt */}
            <div>
              <label className="text-sm text-surface-400 mb-1 block">Prompt</label>
              <textarea className="input-field min-h-[100px] resize-y" placeholder="Describe the image you want to create…"
                        value={prompt} onChange={(e) => setPrompt(e.target.value)} />
              <button onClick={handleEnhance} className="btn-ghost text-xs mt-1 flex items-center gap-1">
                <HiLightBulb /> Enhance prompt
              </button>
            </div>

            {/* Negative prompt */}
            <div>
              <label className="text-sm text-surface-400 mb-1 block">Negative Prompt</label>
              <textarea className="input-field min-h-[60px] resize-y text-sm"
                        placeholder="Things to exclude…"
                        value={negPrompt} onChange={(e) => setNegPrompt(e.target.value)} />
            </div>

            {/* Provider & Model */}
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-sm text-surface-400 mb-1 block">Provider</label>
                <select className="input-field text-sm" value={provider}
                        onChange={(e) => { setProvider(e.target.value); setModel(PROVIDERS.find(p => p.value === e.target.value)?.models[0] || ''); }}>
                  {PROVIDERS.map((p) => <option key={p.value} value={p.value}>{p.label}</option>)}
                </select>
              </div>
              <div>
                <label className="text-sm text-surface-400 mb-1 block">Model</label>
                <select className="input-field text-sm" value={model} onChange={(e) => setModel(e.target.value)}>
                  {currentModels.map((m) => <option key={m} value={m}>{m}</option>)}
                </select>
              </div>
            </div>

            {/* Style */}
            <div>
              <label className="text-sm text-surface-400 mb-1 block">Style Preset</label>
              <select className="input-field text-sm" value={style} onChange={(e) => setStyle(e.target.value)}>
                <option value="">None</option>
                {styles.map((s) => <option key={s.id || s.name} value={s.name}>{s.name}</option>)}
              </select>
            </div>

            {/* Size */}
            <div>
              <label className="text-sm text-surface-400 mb-1 block">Size</label>
              <div className="flex flex-wrap gap-2">
                {SIZES.map((s) => (
                  <button key={s.label}
                          className={`px-3 py-1.5 rounded-lg text-xs border transition-colors ${
                            size.w === s.w && size.h === s.h
                              ? 'border-primary-500 text-primary-400 bg-primary-500/10'
                              : 'border-surface-700 text-surface-400 hover:border-surface-500'
                          }`}
                          onClick={() => setSize({ w: s.w, h: s.h })}>
                    {s.label}
                  </button>
                ))}
              </div>
            </div>

            {/* Advanced */}
            <button className="text-sm text-surface-400 hover:text-white"
                    onClick={() => setShowAdvanced(!showAdvanced)}>
              {showAdvanced ? 'Hide' : 'Show'} Advanced Settings
            </button>

            {showAdvanced && (
              <div className="space-y-3 pt-2 border-t border-surface-800">
                <div>
                  <label className="text-sm text-surface-400 flex justify-between">
                    Steps <span>{steps}</span>
                  </label>
                  <input type="range" min={10} max={100} value={steps}
                         onChange={(e) => setSteps(+e.target.value)}
                         className="w-full accent-primary-500" />
                </div>
                <div>
                  <label className="text-sm text-surface-400 flex justify-between">
                    Guidance <span>{guidance}</span>
                  </label>
                  <input type="range" min={1} max={20} step={0.5} value={guidance}
                         onChange={(e) => setGuidance(+e.target.value)}
                         className="w-full accent-primary-500" />
                </div>
                <div>
                  <label className="text-sm text-surface-400 flex justify-between">
                    Count <span>{count}</span>
                  </label>
                  <input type="range" min={1} max={4} value={count}
                         onChange={(e) => setCount(+e.target.value)}
                         className="w-full accent-primary-500" />
                </div>
              </div>
            )}

            {/* Generate button */}
            <button onClick={handleGenerate} disabled={generating || !prompt.trim()}
                    className="btn-primary w-full flex items-center justify-center gap-2 py-3">
              {generating ? (
                <><HiArrowPath className="animate-spin" /> Generating…</>
              ) : (
                <><HiSparkles /> Generate</>
              )}
            </button>
          </div>
        </div>

        {/* Results */}
        <div className="lg:col-span-2">
          <div className="card p-6 min-h-[400px]">
            {generating ? (
              <div className="flex flex-col items-center justify-center h-full py-20">
                <div className="w-16 h-16 rounded-full border-4 border-primary-500 border-t-transparent animate-spin mb-4" />
                <p className="text-surface-400">Creating your masterpiece…</p>
              </div>
            ) : generatedImages.length > 0 ? (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {generatedImages.map((img) => (
                  <div key={img.id} className="rounded-xl overflow-hidden bg-surface-800 border border-surface-700">
                    <img src={`/api/files/generated/${img.filename}`} alt={img.prompt}
                         className="w-full object-contain" />
                    <div className="p-3">
                      <p className="text-xs text-surface-400 truncate">{img.prompt}</p>
                      <div className="flex items-center gap-2 mt-1">
                        <span className="text-xs text-primary-400">{img.provider}</span>
                        <span className="text-xs text-surface-500">{img.width}×{img.height}</span>
                        {img.generation_time && (
                          <span className="text-xs text-surface-500">{img.generation_time.toFixed(1)}s</span>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="flex flex-col items-center justify-center h-full py-20 text-center">
                <HiSparkles className="text-6xl text-surface-700 mb-4" />
                <p className="text-surface-400 text-lg">Your creations will appear here</p>
                <p className="text-surface-500 text-sm mt-1">Enter a prompt and click Generate</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
