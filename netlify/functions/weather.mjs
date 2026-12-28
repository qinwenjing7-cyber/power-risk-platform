import crypto from 'node:crypto';

const DEFAULT_API_HOST = 'https://nq2tuphf9j.re.qweatherapi.com';
const DEFAULT_CREDENTIAL_ID = 'C8WJXTKWHU';
const DEFAULT_PROJECT_ID = '3KTHBB4MAT';

const ALLOWED_PATHS = new Set(['/weather/now', '/historical/weather']);

const CACHE_HEADERS = {
  '/weather/now': 'public, max-age=300, s-maxage=600, stale-while-revalidate=300',
  '/historical/weather': 'public, max-age=43200, s-maxage=86400',
};

function jsonResponse(statusCode, payload, extraHeaders = {}) {
  return {
    statusCode,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      ...extraHeaders,
    },
    body: typeof payload === 'string' ? payload : JSON.stringify(payload),
  };
}

function base64Url(input) {
  return Buffer.from(input)
    .toString('base64')
    .replace(/\+/g, '-')
    .replace(/\//g, '_')
    .replace(/=+$/, '');
}

function createEdDsaJwt(privateKeyPem) {
  const normalizedPem = privateKeyPem.replace(/\\n/g, '\n').trim();
  const privateKey = crypto.createPrivateKey(normalizedPem);
  const now = Math.floor(Date.now() / 1000);
  const header = {
    alg: 'EdDSA',
    kid: process.env.QWEATHER_CREDENTIAL_ID || DEFAULT_CREDENTIAL_ID,
  };
  const payload = {
    sub: process.env.QWEATHER_PROJECT_ID || DEFAULT_PROJECT_ID,
    iat: now - 30,
    exp: now + 600,
  };
  const signingInput = `${base64Url(JSON.stringify(header))}.${base64Url(JSON.stringify(payload))}`;
  const signature = crypto.sign(null, Buffer.from(signingInput), privateKey);
  return `${signingInput}.${base64Url(signature)}`;
}

export async function handler(event) {
  if (event.httpMethod !== 'GET') {
    return jsonResponse(405, { code: '405', message: 'Method Not Allowed' });
  }

  const rawPath = event.path || '';
  const subPath = rawPath
    .replace(/^\/\.netlify\/functions\/weather/, '')
    .replace(/^\/api\/weather/, '');

  if (!ALLOWED_PATHS.has(subPath)) {
    return jsonResponse(403, { code: '403', message: 'Endpoint not allowed' });
  }

  const params = event.queryStringParameters || {};
  const location = params.location || '';
  if (!/^\d{9}$/.test(location)) {
    return jsonResponse(400, { code: '400', message: 'Invalid location parameter' });
  }

  const upstreamParams = new URLSearchParams({ location });
  if (subPath === '/historical/weather') {
    const date = params.date || '';
    if (!/^\d{8}$/.test(date)) {
      return jsonResponse(400, { code: '400', message: 'Invalid date parameter' });
    }
    upstreamParams.set('date', date);
  }

  const apiHost = (process.env.QWEATHER_API_HOST || DEFAULT_API_HOST).replace(/\/$/, '');
  const apiKey = process.env.QWEATHER_API_KEY || process.env.VITE_WEATHER_API_KEY || '';
  const privateKey = process.env.QWEATHER_PRIVATE_KEY || '';

  const headers = { Accept: 'application/json' };
  if (apiKey) {
    headers['X-QW-Api-Key'] = apiKey;
    upstreamParams.set('key', apiKey);
  } else if (privateKey) {
    try {
      headers.Authorization = `Bearer ${createEdDsaJwt(privateKey)}`;
    } catch (err) {
      return jsonResponse(500, {
        code: '500',
        message: `Failed to sign JWT: ${err instanceof Error ? err.message : 'unknown error'}`,
      });
    }
  } else {
    return jsonResponse(503, {
      code: '503',
      message: 'Server missing QWEATHER_API_KEY or QWEATHER_PRIVATE_KEY',
    });
  }

  const upstreamUrl = `${apiHost}/v7${subPath}?${upstreamParams.toString()}`;

  try {
    const res = await fetch(upstreamUrl, { headers });
    const body = await res.text();
    const cacheControl = res.ok
      ? CACHE_HEADERS[subPath]
      : 'no-store';

    return jsonResponse(res.status, body, { 'Cache-Control': cacheControl });
  } catch (err) {
    return jsonResponse(502, {
      code: '502',
      message: `Upstream weather request failed: ${err instanceof Error ? err.message : 'unknown error'}`,
    });
  }
}
