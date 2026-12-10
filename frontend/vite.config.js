import { defineConfig, loadEnv } from 'vite';

export default defineConfig(({ command, mode }) => {
  const env = loadEnv(mode, process.cwd(), 'VITE_');
  if (command === 'build' && process.env.NETLIFY === 'true') {
    let api;
    try {
      api = new URL(env.VITE_API_BASE_URL?.trim());
    } catch {
      throw new Error('Set VITE_API_BASE_URL to the public HTTPS API origin in Netlify.');
    }
    const host = api.hostname.replace(/\.$/, '');
    if (api.protocol !== 'https:' || api.username || api.password || api.pathname !== '/' || api.search || api.hash
      || !host.includes('.') || host.endsWith('.localhost') || /^[\d.]+$/.test(host)) {
      throw new Error('VITE_API_BASE_URL must be a public HTTPS API origin without credentials, path, query or fragment.');
    }
  }

  return {
    preview: { proxy: { '/api': 'http://127.0.0.1:8000' } },
  };
});
