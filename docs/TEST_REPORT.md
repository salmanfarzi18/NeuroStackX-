# Test report

The baseline executive-brain run passed 132 tests. The first baseline frontend build hit a Windows Turbopack subprocess error, while an integrated Webpack build completed with TypeScript checks. The baseline ESLint run reported 462 errors and 117 warnings across legacy modules.

The platform integration suite in `backend/tests/test_platform.py` passed eight tests. It covers persistence, session and role enforcement, recovery, audited stock changes, the assistant’s unavailable state, and a model-tool integration test using a simulated provider response and actual test records.

The final Next.js 16.4.6 production build and Windows Edge browser smoke passed. Browser checks covered public routes and a real 404, keyboard navigation, mobile navigation and layout, reduced motion, contact and demo receipts, the administrator inbox, login and logout, dashboard APIs, and a protected WebSocket ping. Desktop and 390 px mobile screenshots are in the workspace output folder.

Single local homepage samples measured LCP at 400 ms desktop and 148 ms mobile, with CLS of 0 in both. Production-network results and INP require separate measurement.

A trained YOLO model loaded and detected one item on a repository test image. Model accuracy still needs a separate evaluation.

Live email, model, camera and IoT behavior require staging credentials or authorized devices. Desktop and mobile browser runs are local; field Core Web Vitals require a hosted deployment and traffic.
