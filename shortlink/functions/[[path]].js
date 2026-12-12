// Cloudflare Pages Function entry point (same behaviour as the Worker).
import { redirect } from '../src/redirect.js';

export function onRequest({ request, env }) {
  return redirect(request, env);
}
