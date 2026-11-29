'use strict';

let sessionCsrf = document.querySelector('meta[name="csrf-token"]').content;
let csrfRefresh;

async function refreshCsrf() {
  const response = await fetch('/api/csrf');
  if (!response.ok) throw new Error('Die Sitzung konnte nicht erneuert werden.');
  const {csrf} = await response.json();
  sessionCsrf = csrf;
}

async function sessionRequest(path, method, body) {
  const binary = body instanceof Blob;
  const request = async () => {
    const response = await fetch(path, {
      method,
      headers: {
        'Content-Type': binary ? 'application/octet-stream' : 'application/json',
        'X-CSRF-Token': sessionCsrf
      },
      body: binary || body === undefined ? body : JSON.stringify(body)
    });
    return {response, data: await response.json()};
  };

  const token = sessionCsrf;
  const result = await request();
  if (result.response.status !== 403 || result.data.code !== 'csrf_expired') return result;
  if (token === sessionCsrf) {
    csrfRefresh ??= refreshCsrf().finally(() => { csrfRefresh = undefined; });
    await csrfRefresh;
  }
  return request();
}
