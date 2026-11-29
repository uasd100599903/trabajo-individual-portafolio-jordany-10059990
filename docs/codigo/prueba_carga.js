import http from 'k6/http';
import { check, sleep } from 'k6';

const BASE = 'https://jsonplaceholder.typicode.com';

export const options = {
  stages: [
    { duration: '10s', target: 5 },
    { duration: '20s', target: 10 },
    { duration: '10s', target: 0 }
  ],
  thresholds: {
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<800']
  }
};

export default function () {
  const posts = http.get(BASE + '/posts');
  check(posts, {
    'GET /posts devuelve 200': (r) => r.status === 200,
    'GET /posts devuelve 100 elementos': (r) => r.json().length === 100
  });

  const post = http.get(BASE + '/posts/1');
  check(post, {
    'GET /posts/1 devuelve 200': (r) => r.status === 200,
    'GET /posts/1 tiene id 1': (r) => r.json().id === 1
  });

  const usuarios = http.get(BASE + '/users');
  check(usuarios, {
    'GET /users devuelve 200': (r) => r.status === 200,
    'GET /users devuelve 10 usuarios': (r) => r.json().length === 10
  });

  const noExiste = http.get(BASE + '/posts/99999', {
    responseCallback: http.expectedStatuses(404)
  });
  check(noExiste, {
    'GET /posts/99999 devuelve 404': (r) => r.status === 404
  });

  sleep(1);
}
