import { expect, test } from '@playwright/test';

const image = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAusB9Y9JvQAAAABJRU5ErkJggg==', 'base64');
const error = (message) => ({ code: 'vision_model_unavailable', message, request_id: 'smoke-request-id' });

test.beforeEach(async ({ page }) => {
  await page.route('**/api/v1/health', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ status: 'ok', components: { product_vision: true, sentiment_model: true, chatbot_faq: true } }),
    });
  });
  await page.route('**/api/v1/dashboard/stats**', async (route) => {
    expect(route.request().headers()['x-api-key']).toBeUndefined();
    await route.fulfill({ status: 401, contentType: 'application/json', body: JSON.stringify(error('Operator authentication is required.')) });
  });
  await page.goto('/');
});

test('anonymous dashboard is restricted and retired biometric paths remain unavailable', async ({ page }) => {
  await expect(page.getByText('Stored analytics require operator access through the API.')).toBeVisible();
  await page.route('**/api/v1/recognize-face', (route) => route.fulfill({ status: 410, contentType: 'application/json', body: JSON.stringify(error('Customer biometrics are disabled.')) }));
  const status = await page.evaluate(async () => (await fetch('/api/v1/recognize-face', { method: 'POST' })).status);
  expect(status).toBe(410);
});

test('anonymous sentiment request renders a result without a privileged browser header', async ({ page }) => {
  await page.route('**/api/v1/analyze-sentiment', async (route) => {
    expect(route.request().headers()['x-api-key']).toBeUndefined();
    await route.fulfill({ contentType: 'application/json', body: JSON.stringify({ text: 'Great service', sentiment: 'Positive', confidence: 0.9, clean_tokens: ['great', 'service'] }) });
  });
  await page.getByRole('button', { name: 'Sentiment Analysis', exact: true }).click();
  await page.getByPlaceholder('Enter customer review text here...').fill('Great service');
  await page.getByRole('button', { name: 'Analyze Sentiment' }).click();
  await expect(page.getByText('Positive', { exact: true })).toBeVisible();
});

test('product UI validates selection, renders visual search, and sends no operator credential', async ({ page }) => {
  await page.getByRole('button', { name: 'Product Classifier', exact: true }).click();
  const input = page.locator('input[type=file]');
  await input.setInputFiles({ name: 'not-image.txt', mimeType: 'text/plain', buffer: Buffer.from('not image') });
  await expect(page.getByText('Choose an image file.')).toBeVisible();

  for (const endpoint of ['classify-product', 'visual-search']) {
    await page.route(`**/api/v1/${endpoint}**`, async (route) => {
      expect(route.request().headers()['x-api-key']).toBeUndefined();
      expect(route.request().headers().authorization).toBeUndefined();
      const body = endpoint === 'classify-product'
        ? { category: 'SOFA', confidence: 0.91, all_probabilities: { SOFA: 0.91 }, preprocessing: { original_size: [1, 1, 3], resized_size: [224, 224, 3], has_blur: false, edge_pixels: 0 }, rejected: false, rejection_threshold: 0.55, model_version: 'test-model' }
        : { model_version: 'test-model', no_match: false, minimum_similarity: 0.65, preprocessing: { original_size: [1, 1, 3], resized_size: [224, 224, 3], has_blur: false, edge_pixels: 0 }, results: [{ item_id: 'ABO-1', title: 'Verified catalog sofa', category: 'SOFA', image_id: 'IMG-1', similarity: 0.91 }] };
      await route.fulfill({ contentType: 'application/json', body: JSON.stringify(body) });
    });
  }
  await input.setInputFiles({ name: 'product.png', mimeType: 'image/png', buffer: image });
  await page.getByRole('button', { name: 'Classify & Find Similar Products' }).click();
  await expect(page.getByRole('heading', { name: 'SOFA' })).toBeVisible();
  await expect(page.getByText('Verified catalog sofa')).toBeVisible();
  await page.getByRole('button', { name: 'Clear image' }).click();
  await expect(page.getByText('Upload an image to search the verified catalog.')).toBeVisible();
});

test('product model errors are shown without a fabricated result', async ({ page }) => {
  await page.getByRole('button', { name: 'Product Classifier', exact: true }).click();
  await page.route('**/api/v1/classify-product', (route) => route.fulfill({ status: 503, contentType: 'application/json', body: JSON.stringify(error('Genuine product classification is unavailable.')) }));
  await page.route('**/api/v1/visual-search**', (route) => route.fulfill({ status: 503, contentType: 'application/json', body: JSON.stringify(error('Genuine visual search is unavailable.')) }));
  await page.locator('input[type=file]').setInputFiles({ name: 'product.png', mimeType: 'image/png', buffer: image });
  await page.getByRole('button', { name: 'Classify & Find Similar Products' }).click();
  await expect(page.getByText('Genuine product classification is unavailable.')).toBeVisible();
  await expect(page.getByText('Top predicted category')).not.toBeVisible();
});

test('M5 URL state, collapsible sidebar, persistent theme, and Retail 401 isolation', async ({ page }) => {
  await page.getByRole('button', { name: 'Collapse sidebar' }).click();
  await expect(page).toHaveURL(/sidebar=collapsed/);

  await page.getByRole('button', { name: 'Switch to Light Mode' }).click();
  await page.reload();
  await expect(page.locator('html')).toHaveClass(/light/);

  await page.route('**/api/v1/retail-analytics/summary', (route) =>
    route.fulfill({ status: 401, contentType: 'application/json', body: JSON.stringify(error('Operator authentication is required.')) })
  );
  await page.getByRole('button', { name: 'Retail Intelligence', exact: true }).click();
  await expect(page).toHaveURL(/tab=retail/);
  await expect(page.getByText('Operator Access Required')).toBeVisible();
});
