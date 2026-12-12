// Cloudflare Worker entry point.
import { redirect } from './redirect.js';

export default {
  fetch(request, env) {
    return redirect(request, env);
  },
};
