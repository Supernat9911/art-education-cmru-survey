// Cloudflare Worker entry point.
import { handle } from './redirect.js';

export default {
  fetch(request, env) {
    return handle(request, env);
  },
};
