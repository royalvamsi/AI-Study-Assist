 root /usr/share/nginx/html;
 client_max_body_size 11m;
 server_tokens off;
 add_header Permissions-Policy "geolocation=(), microphone=()" always;
 add_header X-Content-Type-Options nosniff always;
 add_header Referrer-Policy no-referrer;
 add_header Content-Security-Policy "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self' data:; frame-ancestors 'none'; object-src 'none'";
 location /api/ {
   proxy_pass http://api:8000;
   proxy_buffering off;
   proxy_read_timeout 100s;
   proxy_set_header Host $host;
   proxy_set_header X-Study-Client $remote_addr;
   proxy_set_header X-Forwarded-Proto $scheme;
   proxy_set_header X-Forwarded-For $remote_addr;
 }
 location / { try_files $uri /index.html; }
