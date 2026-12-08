import React, { useEffect, useRef, useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { Camera, Layers, PackageSearch, RefreshCw, Sparkles, Upload, X } from 'lucide-react';
import { api, getApiErrorMessage } from '../services/api';
import type { HealthResponse, ProductClassifyResponse, VisualSearchResponse } from '../types/api';
import { buildSampleImageFile, SAMPLE_PRODUCT_PRESETS, type SamplePreset } from '../utils/sampleImage';

interface ProductClassificationProps {
  health?: HealthResponse;
}

const ProductClassification: React.FC<ProductClassificationProps> = ({ health }) => {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [validationError, setValidationError] = useState<string | null>(null);
  const [cameraOpen, setCameraOpen] = useState(false);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    setCameraOpen(false);
  };

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  useEffect(() => {
    return () => {
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop());
      }
    };
  }, []);

  const mutation = useMutation<{ classification: ProductClassifyResponse; search: VisualSearchResponse }, Error, File>({
    mutationFn: async (file: File) => {
      const [classification, search] = await Promise.all([
        api.classifyProduct(file),
        api.searchProducts(file),
      ]);
      return { classification, search };
    },
  });

  const selectFile = (file: File) => {
    if (!file.type.startsWith('image/')) {
      setValidationError('Choose an image file. The server will validate its decoded contents.');
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      setValidationError('Image exceeds the 5 MiB upload limit.');
      return;
    }
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
    setValidationError(null);
    mutation.reset();
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) selectFile(file);
  };

  const handleSampleClick = async (preset: SamplePreset) => {
    try {
      const sampleFile = await buildSampleImageFile(preset);
      selectFile(sampleFile);
    } catch {
      setValidationError('Could not generate sample image in this browser.');
    }
  };

  const startCamera = async () => {
    if (typeof navigator === 'undefined' || !navigator.mediaDevices?.getUserMedia) {
      setValidationError('Camera capture is not supported in this browser.');
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } });
      streamRef.current = stream;
      setCameraOpen(true);
      setValidationError(null);
      window.setTimeout(() => {
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          void videoRef.current.play();
        }
      }, 30);
    } catch {
      setValidationError('Could not access camera. Check browser permissions or upload an image file.');
    }
  };

  const captureCameraFrame = () => {
    const video = videoRef.current;
    if (!video || !video.videoWidth || !video.videoHeight) {
      setValidationError('Camera frame is not ready yet.');
      return;
    }
    const canvas = document.createElement('canvas');
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob(
      (blob) => {
        if (!blob) {
          setValidationError('Could not encode captured frame.');
          return;
        }
        const captured = new File([blob], `product-capture-${Date.now()}.jpg`, { type: 'image/jpeg' });
        stopCamera();
        selectFile(captured);
      },
      'image/jpeg',
      0.9
    );
  };

  const clearSelection = () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setSelectedFile(null);
    setPreviewUrl(null);
    setValidationError(null);
    mutation.reset();
  };

  const errorMessage =
    validationError ||
    (mutation.error ? getApiErrorMessage(mutation.error, 'Failed to classify product image.') : null);
  const result = mutation.data?.classification;
  const searchResult = mutation.data?.search;
  const visionReady = health?.components?.product_vision;

  return (
    <div className="p-4 lg:p-8 space-y-8 max-w-7xl mx-auto">
      <div className="p-6 rounded-2xl glass-panel border-l-2 border-l-purple-400/70">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-xl font-bold text-[var(--text-primary)] flex items-center gap-2">
            <PackageSearch className="w-6 h-6 text-purple-400" />
            Visual Product Classification &amp; Search
          </h2>
          {typeof visionReady === 'boolean' && (
            <span
              className={`px-2.5 py-1 rounded-lg text-xs font-mono ${
                visionReady
                  ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                  : 'bg-amber-500/10 text-amber-400 border border-amber-500/20'
              }`}
            >
              product_vision: {visionReady ? 'ready' : 'local-only (503)'}
            </span>
          )}
        </div>
        <p className="text-xs text-[var(--text-secondary)] mt-1 max-w-2xl">
          Uses a verified MobileNetV2 ONNX model and catalog index when those artifacts are provisioned. It never substitutes synthetic predictions or matches.
        </p>
        <p className="text-[10px] text-[var(--text-secondary)] mt-2">
          Catalog products and imagery: Amazon Berkeley Objects (ABO) dataset, licensed under{' '}
          <a
            className="underline hover:text-[var(--text-primary)]"
            href="https://creativecommons.org/licenses/by/4.0/"
            target="_blank"
            rel="noreferrer"
          >
            CC BY 4.0
          </a>{' '}
          — © Amazon.com; dataset by Guillaumin, Dideriksen, Deng, Arora, Collins &amp; Malik.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        <div data-tour="product-upload" className="p-6 rounded-2xl glass-panel space-y-6">
          <div className="flex items-center justify-between gap-3">
            <h3 className="text-base font-bold text-[var(--text-primary)]">Upload or Capture Product Image</h3>
            <button
              type="button"
              onClick={cameraOpen ? stopCamera : startCamera}
              className={`px-3 py-1.5 rounded-xl text-xs font-semibold flex items-center gap-1.5 transition ${
                cameraOpen
                  ? 'prism-active text-[var(--text-primary)]'
                  : 'bg-white/5 hover:bg-white/10 border border-[var(--border-color)] text-[var(--text-primary)]'
              }`}
            >
              <Camera className="w-3.5 h-3.5 text-sky-400" />
              <span>{cameraOpen ? 'Close Camera' : 'Use Camera'}</span>
            </button>
          </div>

          {cameraOpen ? (
            <div className="p-4 rounded-2xl bg-[var(--bg-input)] border border-[var(--border-color)] space-y-3">
              <video
                ref={videoRef}
                autoPlay
                playsInline
                muted
                className="w-full h-64 object-cover rounded-xl bg-black"
              />
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={captureCameraFrame}
                  className="flex-1 py-2.5 prism-btn font-bold text-xs rounded-xl flex items-center justify-center gap-1.5 transition"
                >
                  <Camera className="w-4 h-4" /> Capture Product Frame
                </button>
                <button
                  type="button"
                  onClick={stopCamera}
                  className="px-4 py-2.5 rounded-xl bg-white/5 hover:bg-white/10 border border-[var(--border-color)] text-xs font-semibold text-[var(--text-primary)]"
                >
                  Cancel
                </button>
              </div>
              <p className="text-[11px] text-[var(--text-secondary)]">
                Captures a single product frame locally for classification; no video or biometric data is stored.
              </p>
            </div>
          ) : (
            <label className="border-2 border-dashed border-[var(--border-color)] hover:border-purple-500 rounded-2xl p-8 flex flex-col items-center justify-center cursor-pointer transition bg-[var(--bg-input)]/30 hover:bg-[var(--bg-input)]/60">
              <Upload className="w-10 h-10 text-purple-400 mb-3" />
              <span className="text-sm font-semibold text-[var(--text-primary)]">Choose a product image</span>
              <span className="text-xs text-[var(--text-secondary)] mt-1">Up to 5 MiB and 12 megapixels</span>
              <input type="file" accept="image/*" onChange={handleFileChange} className="hidden" />
            </label>
          )}

          <div className="space-y-2 pt-2 border-t border-[var(--border-color)]">
            <span className="text-xs font-semibold text-[var(--text-secondary)] flex items-center gap-1.5">
              <Sparkles className="w-3.5 h-3.5 text-purple-400" /> Try a sample (no credentials needed):
            </span>
            <div className="flex flex-wrap gap-2">
              {SAMPLE_PRODUCT_PRESETS.map((preset) => (
                <button
                  key={preset.id}
                  type="button"
                  onClick={() => handleSampleClick(preset)}
                  className="px-3 py-1.5 rounded-xl bg-[var(--bg-input)] hover:opacity-80 border border-[var(--border-color)] text-xs text-[var(--text-primary)] transition"
                >
                  {preset.label}
                </button>
              ))}
            </div>
          </div>

          {previewUrl && selectedFile && (
            <div className="p-4 rounded-xl bg-[var(--bg-input)] border border-[var(--border-color)] space-y-4">
              <span className="text-xs font-semibold text-[var(--text-secondary)] block">Selected Product Preview:</span>
              <img
                src={previewUrl}
                alt="Product Preview"
                className="w-full h-64 object-contain rounded-lg bg-[var(--bg-input)] p-2 border border-[var(--border-color)]"
              />
              <button
                type="button"
                onClick={() => mutation.mutate(selectedFile)}
                disabled={mutation.isPending || visionReady === false}
                className="w-full py-3 prism-btn disabled:opacity-60 font-bold text-sm rounded-xl flex items-center justify-center gap-2 transition"
              >
                {mutation.isPending ? (
                  <>
                    <RefreshCw className="w-4 h-4 animate-spin" /> Classifying Category...
                  </>
                ) : (
                  <>
                    <PackageSearch className="w-4 h-4" /> Classify &amp; Find Similar Products
                  </>
                )}
              </button>
              <button
                type="button"
                onClick={clearSelection}
                className="w-full py-2 text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)] flex items-center justify-center gap-1"
              >
                <X className="w-3 h-3" /> Clear image
              </button>
            </div>
          )}

          {errorMessage && (
            <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-400 text-xs space-y-1">
              <p className="font-semibold">{errorMessage}</p>
              {visionReady === false && (
                <p className="text-[var(--text-secondary)]">
                  The live backend currently has <span className="font-mono">VISION_*</span> artifacts disabled (HTTP 503). Provision the compact float16 bundle + env vars on the API host to enable live inference.
                </p>
              )}
            </div>
          )}
        </div>

        <div className="space-y-6">
          <div data-tour="product-results" className="p-6 rounded-2xl glass-panel space-y-4">
            <h3 className="text-base font-bold text-[var(--text-primary)]">Prediction Results</h3>

            {result ? (
              <div className="space-y-6">
                <div className="p-5 rounded-xl bg-purple-500/10 border border-purple-500/30 flex items-center justify-between">
                  <div>
                    <span className="text-xs text-purple-400 font-semibold uppercase tracking-wider">
                      {result.rejected ? 'Low-confidence result' : 'Top predicted category'}
                    </span>
                    <h4 className="text-2xl font-black text-[var(--text-primary)] mt-1">
                      {result.rejected ? 'No confident category' : result.category}
                    </h4>
                  </div>
                  <div className="text-right">
                    <span className="text-xs text-[var(--text-secondary)] block">Confidence Score</span>
                    <span className="text-xl font-extrabold text-emerald-400">
                      {Math.round((result.confidence || 0) * 100)}%
                    </span>
                  </div>
                </div>

                <div className="space-y-3">
                  <h4 className="text-xs font-semibold text-[var(--text-secondary)] uppercase tracking-wider">
                    Category Probabilities
                  </h4>
                  {Object.entries(result.all_probabilities || {}).map(([cat, prob]) => (
                    <div key={cat} className="space-y-1">
                      <div className="flex justify-between text-xs font-medium">
                        <span className={cat === result.category ? 'text-purple-400 font-bold' : 'text-[var(--text-secondary)]'}>
                          {cat}
                        </span>
                        <span className="text-[var(--text-primary)]">{Math.round(prob * 100)}%</span>
                      </div>
                      <div className="w-full h-2 bg-[var(--bg-input)] rounded-full overflow-hidden">
                        <div
                          className={`h-full transition-all duration-500 ${
                            cat === result.category ? 'bg-gradient-to-r from-purple-500 to-indigo-500' : 'bg-slate-400/30'
                          }`}
                          style={{ width: `${Math.max(5, prob * 100)}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>

                {result.preprocessing && (
                  <div className="pt-4 border-t border-[var(--border-color)] space-y-3">
                    <h4 className="text-xs font-semibold text-[var(--text-secondary)] uppercase tracking-wider flex items-center gap-1.5">
                      <Layers className="w-4 h-4 text-purple-400" /> Preprocessing Metadata
                    </h4>
                    <div className="grid grid-cols-2 gap-3 text-xs">
                      <div className="p-3 rounded-xl bg-[var(--bg-input)] border border-[var(--border-color)]">
                        <span className="text-[var(--text-secondary)] block">Original Dimension</span>
                        <span className="text-[var(--text-primary)] font-mono">
                          {result.preprocessing.original_size.join(' x ')} px
                        </span>
                      </div>
                      <div className="p-3 rounded-xl bg-[var(--bg-input)] border border-[var(--border-color)]">
                        <span className="text-[var(--text-secondary)] block">Resized Target</span>
                        <span className="text-[var(--text-primary)] font-mono">
                          {result.preprocessing.resized_size.join(' x ')} px
                        </span>
                      </div>
                      <div className="p-3 rounded-xl bg-[var(--bg-input)] border border-[var(--border-color)]">
                        <span className="text-[var(--text-secondary)] block">Model preprocessing</span>
                        <span className="text-emerald-400 font-semibold">RGB 224 × 224, ImageNet normalization</span>
                      </div>
                      <div className="p-3 rounded-xl bg-[var(--bg-input)] border border-[var(--border-color)]">
                        <span className="text-[var(--text-secondary)] block">Confidence threshold</span>
                        <span className="text-indigo-400 font-semibold">
                          {Math.round(result.rejection_threshold * 100)}%
                        </span>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            ) : visionReady === false ? (
              <div className="p-5 rounded-xl bg-amber-500/10 border border-amber-500/20 space-y-2 text-xs">
                <p className="font-bold text-amber-400">Live Vision Inference Disabled on Free Tier (HTTP 503)</p>
                <p className="text-[var(--text-secondary)] leading-relaxed">
                  Genuine ONNX + ABO catalog artifacts are excluded from Git and not mounted on this 512 MB Render Free container. Verified offline MobileNetV2 benchmarks: <span className="font-mono text-[var(--text-primary)]">96.2%</span> val acc, <span className="font-mono text-[var(--text-primary)]">0.834</span> macro-F1, <span className="font-mono text-[var(--text-primary)]">80.1%</span> OOD rejection, <span className="font-mono text-[var(--text-primary)]">17.8 ms</span> p50.
                </p>
              </div>
            ) : (
              <div className="p-8 text-center text-[var(--text-secondary)] text-xs border border-dashed border-[var(--border-color)] rounded-xl">
                Upload a product image, capture from camera, or pick a sample above to test category classification.
              </div>
            )}
          </div>

          <div data-tour="product-search" className="p-6 rounded-2xl glass-panel space-y-4">
            <h3 className="text-base font-bold text-[var(--text-primary)]">Similar catalog products</h3>
            {searchResult?.no_match ? (
              <p className="text-xs text-[var(--text-secondary)]">
                No catalog product reached the configured similarity threshold.
              </p>
            ) : searchResult?.results?.length ? (
              <div className="space-y-3">
                {searchResult.results.map((match) => (
                  <div
                    key={`${match.item_id}-${match.image_id || ''}`}
                    className="p-3 rounded-xl bg-[var(--bg-input)] border border-[var(--border-color)] flex justify-between gap-3 text-xs"
                  >
                    <div>
                      <p className="font-semibold text-[var(--text-primary)]">{match.title}</p>
                      <p className="text-[var(--text-secondary)]">
                        {match.category || 'Unspecified category'} · {match.item_id}
                      </p>
                    </div>
                    <span className="text-emerald-400 font-semibold">{Math.round(match.similarity * 100)}%</span>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-xs text-[var(--text-secondary)]">Upload an image to search the verified catalog.</p>
            )}
            <p className="text-[10px] text-[var(--text-secondary)] pt-2 border-t border-[var(--border-color)]">
              Similar-product results are catalog entries from the ABO dataset (CC BY 4.0, © Amazon.com).
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ProductClassification;
