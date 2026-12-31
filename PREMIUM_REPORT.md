# Editorial premium refinement

Baseline: Editorial Edition archive. All 129 non-frontend files byte-identical. Changed existing files:
- frontend/src/index.css
- frontend/src/components/DatasetUploadWorkspace.tsx
- frontend/src/components/Layout.tsx
- frontend/src/components/InvestigationWorkspace.tsx
- frontend/src/components/Registry.tsx
- frontend/src/pages/CorrelationsPage.tsx
- frontend/src/pages/LoginPage.tsx
- frontend/src/pages/DashboardPage.tsx
- frontend/src/components/chat/ChatWindow.tsx
- frontend/src/components/chat/forensic-chat.css

Production build blocked by npm registry DNS failure and absent React dependencies. Browser screenshots and runtime regression not completed. No populated operational database in baseline. No new functional features. Shared design system plus targeted login, dashboard, navigation, registry, dossier, correlation, ingestion and assistant changes; remaining routes inherit shared styling, not individually browser-verified. No new fonts bundled; system fonts used. No fake charts or data.
