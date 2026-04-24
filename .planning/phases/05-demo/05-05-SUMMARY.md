---
phase: 05-demo
plan: 05
subsystem: frontend
tags: [react, vite, antd, pro-layout, axios, react-router-dom, typescript]

# Dependency graph
requires:
  - phase: 05-02
    provides: "Admin API backend with 15 endpoints at /admin/api/*"
  - phase: 05-03
    provides: "Alert service with DingTalk webhook integration"
provides:
  - "React SPA build toolchain in app/frontend/ (Vite + TypeScript)"
  - "Axios API client with JWT interceptor and 401 redirect"
  - "React Router with 9 admin routes and auth guard"
  - "ProLayout sidebar with 4 menu items (dashboard, schemes, logs, alerts)"
  - "Placeholder page components for Plan 07 full implementations"
affects: [05-06, 05-07]

# Tech tracking
tech-stack:
  added: [react@19, antd@6, @ant-design/pro-components@2, @ant-design/pro-layout@7, axios@1, react-router-dom@7, vite@8]
  patterns: [axios-jwt-interceptor, react-router-auth-guard, pro-layout-sidebar, vite-base-path-proxy]

key-files:
  created:
    - app/frontend/src/services/api.ts
    - app/frontend/src/components/AuthLayout.tsx
    - app/frontend/src/components/AppSider.tsx
    - app/frontend/src/vite-env.d.ts
    - app/frontend/.npmrc
  modified:
    - app/frontend/vite.config.ts
    - app/frontend/index.html
    - app/frontend/src/App.tsx
    - app/frontend/src/main.tsx
    - .gitignore

key-decisions:
  - "legacy-peer-deps in .npmrc because @ant-design/pro-components lists antd ^4||^5 but works with antd 6.x"
  - "BrowserRouter with basename=/admin for SPA routing under /admin/ prefix"
  - "JWT stored in localStorage with axios request interceptor for Bearer token injection"
  - "ProLayout with mix layout for collapsible sidebar + top header"
  - "Placeholder page components (plain divs) for Plan 07 to replace with full implementations"

patterns-established:
  - "API client pattern: axios instance with baseURL=/admin/api, request interceptor for JWT, response interceptor for 401"
  - "Auth guard pattern: RequireAuth component checking localStorage token, redirect to /admin/login if missing"
  - "Route structure: public /login route + nested protected routes under AuthLayout with Outlet"
  - "Menu configuration: menuItems array in AppSider.tsx shared with AuthLayout.tsx"

requirements-completed: [WEB-01, WEB-02, WEB-03, WEB-04]

# Metrics
duration: 12min
completed: 2026-04-24
---

# Phase 05 Plan 05: React Frontend Infrastructure Summary

React SPA build toolchain with Vite, Ant Design 6, and Pro Components; Axios API client with JWT interceptor; React Router with 9 admin routes and auth guard; ProLayout sidebar with 4 navigation items.

## Performance

- **Duration:** 12 min
- **Started:** 2026-04-24T03:53:33Z
- **Completed:** 2026-04-24T04:05:34Z
- **Tasks:** 2
- **Files modified:** 10

## Accomplishments
- Complete React + TypeScript + Vite project in app/frontend/ with antd 6, pro-components, axios, react-router-dom
- Axios API client covering all 5 API domains (auth, schemes, logs, dashboard, alerts) with JWT injection and 401 auto-redirect
- React Router defining all 9 admin routes with auth guard and ProLayout wrapper
- ProLayout sidebar with 4 Chinese-labeled menu items matching UI-SPEC.md navigation spec
- `npm run build` succeeds producing dist/ output (index.html + JS bundle)

## Task Commits

Each task was committed atomically:

1. **Task 1: Initialize React project with Vite and install dependencies** - `99fb3ca` (chore)
2. **Task 2: Create API client, routing, layout shell, and app entry point** - `28ab094` (feat)

## Files Created/Modified
- `app/frontend/package.json` - Project manifest with all frontend dependencies
- `app/frontend/vite.config.ts` - Vite config with base=/admin/ and API proxy to FastAPI
- `app/frontend/index.html` - Entry HTML with title "YiDa-Kingdee Admin"
- `app/frontend/.npmrc` - legacy-peer-deps=true for pro-components compatibility
- `app/frontend/src/vite-env.d.ts` - Vite client type declarations
- `app/frontend/src/services/api.ts` - Axios instance with JWT interceptor and all API functions
- `app/frontend/src/components/AuthLayout.tsx` - ProLayout sidebar wrapper with navigation and logout
- `app/frontend/src/components/AppSider.tsx` - Sidebar menu configuration (4 items)
- `app/frontend/src/App.tsx` - React Router with 9 routes, auth guard, placeholder components
- `app/frontend/src/main.tsx` - React 19 root render entry point
- `.gitignore` - Added node_modules/ exclusion

## Decisions Made
- Used .npmrc with legacy-peer-deps because @ant-design/pro-components declares antd ^4||^5 as peer dependency but functionally works with antd 6.x (known ecosystem lag on peer dep declarations)
- BrowserRouter with basename="/admin" to match the /admin/ serving path from FastAPI StaticFiles
- JWT stored in localStorage (accepted XSS risk per threat model T-05-17a; no dangerouslySetInnerHTML used, CSP headers recommended in Nginx)
- All page components are minimal placeholder divs -- Plan 07 will replace each with full ProTable/ProForm implementations

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Added .npmrc with legacy-peer-deps**
- **Found during:** Task 1 (dependency installation)
- **Issue:** npm install fails with ERESOLVE because @ant-design/pro-components and @ant-design/pro-layout declare antd ^4||^5 as peer dependency but npm resolves antd@6.x. npm strict peer deps rejects the install.
- **Fix:** Created app/frontend/.npmrc with legacy-peer-deps=true to bypass the peer dep conflict. The pro-components library works correctly with antd 6.x despite the outdated peer dep range.
- **Files modified:** app/frontend/.npmrc
- **Verification:** npm install succeeds, npm run build succeeds
- **Committed in:** 99fb3ca (part of task 1 commit)

**2. [Rule 3 - Blocking] Added node_modules/ to root .gitignore**
- **Found during:** Task 1 (post-install git staging)
- **Issue:** Root .gitignore lacked node_modules exclusion, would risk committing node_modules if not caught
- **Fix:** Added "# Node.js\nnode_modules/" section to root .gitignore
- **Files modified:** .gitignore
- **Verification:** git status no longer shows node_modules/
- **Committed in:** 99fb3ca (part of task 1 commit)

---

**Total deviations:** 2 auto-fixed (2 blocking)
**Impact on plan:** Both fixes essential for project initialization. No scope creep.

## Issues Encountered
- Peer dependency conflict between antd 6.x and @ant-design/pro-components 2.x (declares antd ^4||^5). Resolved with legacy-peer-deps in .npmrc. This is a known ecosystem issue -- pro-components peer dep range has not been updated for antd 6.x yet.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Frontend build infrastructure complete and verified
- API client ready for use in page components (Plan 07)
- Route structure and auth guard ready for page component integration
- ProLayout sidebar renders correctly with 4 navigation items
- All placeholder components are clearly labeled for Plan 07 replacement

---
*Phase: 05-demo*
*Completed: 2026-04-24*

## Self-Check: PASSED

- All 11 files verified present on disk
- Both commits (99fb3ca, 28ab094) verified in git log
