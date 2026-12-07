export interface SamplePreset {
  id: string;
  label: string;
  filename: string;
  draw: (ctx: CanvasRenderingContext2D) => void;
}

export const SAMPLE_PRODUCT_PRESETS: SamplePreset[] = [
  {
    id: 'shoe',
    label: 'Try sample: Sneaker',
    filename: 'sample-sneaker.png',
    draw: (ctx) => {
      ctx.fillStyle = '#f8fafc';
      ctx.fillRect(0, 0, 224, 224);
      ctx.fillStyle = '#1e293b';
      ctx.beginPath();
      ctx.roundRect(38, 122, 148, 36, 14);
      ctx.fill();
      ctx.fillStyle = '#4f46e5';
      ctx.beginPath();
      ctx.moveTo(46, 124);
      ctx.lineTo(78, 78);
      ctx.lineTo(132, 92);
      ctx.lineTo(178, 118);
      ctx.lineTo(178, 128);
      ctx.lineTo(46, 128);
      ctx.closePath();
      ctx.fill();
    },
  },
  {
    id: 'bag',
    label: 'Try sample: Tote Bag',
    filename: 'sample-bag.png',
    draw: (ctx) => {
      ctx.fillStyle = '#f8fafc';
      ctx.fillRect(0, 0, 224, 224);
      ctx.strokeStyle = '#78350f';
      ctx.lineWidth = 8;
      ctx.beginPath();
      ctx.arc(112, 74, 26, Math.PI, 0);
      ctx.stroke();
      ctx.fillStyle = '#92400e';
      ctx.beginPath();
      ctx.roundRect(56, 78, 112, 108, 10);
      ctx.fill();
    },
  },
  {
    id: 'electronics',
    label: 'Try sample: Headphones',
    filename: 'sample-headphones.png',
    draw: (ctx) => {
      ctx.fillStyle = '#f8fafc';
      ctx.fillRect(0, 0, 224, 224);
      ctx.strokeStyle = '#0f172a';
      ctx.lineWidth = 10;
      ctx.beginPath();
      ctx.arc(112, 108, 56, Math.PI, 0);
      ctx.stroke();
      ctx.fillStyle = '#334155';
      ctx.beginPath();
      ctx.roundRect(46, 106, 24, 52, 10);
      ctx.roundRect(154, 106, 24, 52, 10);
      ctx.fill();
    },
  },
];

export async function buildSampleImageFile(preset: SamplePreset): Promise<File> {
  const canvas = document.createElement('canvas');
  canvas.width = 224;
  canvas.height = 224;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    preset.draw(ctx);
  }
  const blob = await new Promise<Blob>((resolve, reject) => {
    canvas.toBlob((b) => (b ? resolve(b) : reject(new Error('Could not generate sample PNG'))), 'image/png');
  });
  return new File([blob], preset.filename, { type: 'image/png' });
}
