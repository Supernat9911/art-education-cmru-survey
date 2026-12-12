import { sharePage } from './share.js';

// Short links -> the real app on Cloud Run. Shared by the Worker (src/index.js)
// and the Pages Function (functions/[[path]].js).
// The real address is NOT stored in the repo. Set it in Cloudflare as the variable
// TARGET_URL = https://cmru-survey-XXXX.asia-southeast1.run.app
const ROUTES = {
  '': '/',                 // home: respondents pick their group
  '1': '/survey/0',        // group 1: graduate employers and art teachers
  '2': '/survey/1',        // group 2: students and alumni
  '3': '/survey/2',        // group 3: experts and stakeholders
  'admin': '/admin',       // admin dashboard (Google login, checked on the server)
  'login': '/login',
  'qr': '/admin/share',    // admin: links and QR codes
};

function target(env, path) {
  const base = String(env.TARGET_URL || '').trim().replace(/\/+$/, '');
  if (!/^https:\/\/[a-z0-9.-]+$/i.test(base)) return null;
  const key = String(path || '').replace(/^\/+|\/+$/g, '').toLowerCase();
  return base + (ROUTES[key] ?? '/');  // unknown paths go to the home page
}

export function redirect(request, env) {
  const url = target(env || {}, new URL(request.url).pathname);
  if (!url) {
    return new Response('ยังไม่ได้ตั้งค่า TARGET_URL ใน Cloudflare', {
      status: 503, headers: { 'content-type': 'text/plain; charset=utf-8', 'cache-control': 'no-store' },
    });
  }
  return new Response(null, {
    status: 302,
    headers: { location: url, 'cache-control': 'no-store', 'referrer-policy': 'no-referrer', 'x-robots-tag': 'noindex' },
  });
}

// Entry used by the Worker and the Pages Function: /share is served here,
// every other path redirects to the app.
export function handle(request, env) {
  const url = new URL(request.url);
  if (url.pathname.replace(/\/+$/, '').toLowerCase() === '/share') {
    return sharePage(url.origin, Boolean(target(env || {}, '/')));
  }
  return redirect(request, env);
}
