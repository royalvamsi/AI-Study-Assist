# Trust boundaries

Use the same origin for the website and API. Non-GET requests require X-Study set to 1. Session cookies are HttpOnly and SameSite Strict. Set COOKIE_SECURE=1 behind TLS. Sessions expire after a day. A signed-in user also needs a separate ADMIN_TOKEN of at least 24 characters to fetch the benchmark report.

Passwords use salted scrypt. All reads and writes use the session owner. The API stores extracted text and derived records in the database. Deleting a document leaves saved answers and practice history. Account deletion removes records and sessions from the active database. Establish independent backup retention and concurrent deletion safeguards before public use.

Limits include 10 MB uploads, 100 PDF pages, 500 passage windows and bounded in-process OCR. Use an upstream body limit, isolated parser workers and centralized quotas before accepting untrusted public traffic. Compose uses Redis quotas and a separate worker. A standalone development server still uses process-local throttles. Configure trusted proxy headers and verify client-address attribution before public deployment. Registration does not verify email or implement password recovery.

Provider calls can include selected text, prior messages and learning preferences. Model calls are disabled in the browser suite. No application secrets belong in Vite variables, Git or screenshots.
