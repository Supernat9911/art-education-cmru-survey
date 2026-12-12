// Cloudflare Pages Function entry point (same behaviour as the Worker).
import { handle } from '../src/redirect.js';

export function onRequest({ request, env }) {
  return handle(request, env);
}
