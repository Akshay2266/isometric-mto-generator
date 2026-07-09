# Frontend Architecture

## Overview
This document outlines the frontend architecture for the Isometric MTO Generator application. The frontend is built with Next.js 16, React 19, TypeScript 5.7, Tailwind CSS 4, and follows modern React practices with hooks and functional components.

## Architecture Overview

```
src/
├── app/                    # Next.js app router (pages and layouts)
│   ├── page.tsx           # Main upload page
│   ├── layout.tsx         # Root layout
│   └── loading.tsx        # Loading state
├── components/             # Shared UI components
│   ├── ui/                # Primitive reusable components
│   │   ├── Button.tsx
│   │   ├── Card.tsx
│   │   ├── Alert.tsx
│   │   ├── Table.tsx
│   │   ├── Spinner.tsx
│   │   └── ...
│   ├── upload/            # Upload-specific components
│   │   ├── Dropzone.tsx
│   │   └── UploadForm.tsx
│   ├── results/           # Results display components
│   │   ├── MetadataCard.tsx
│   │   ├── SummaryCard.tsx
│   │   ├── MTOTable.tsx
│   │   └── ResultsDashboard.tsx
│   └── layout/            # Layout components
│       ├── Header.tsx
│       └── Footer.tsx
├── services/              # Service layer for API communication
│   ├── apiClient.ts       # Low-level HTTP client
│   └── mtoService.ts      # Domain-specific API service
├── hooks/                 # Custom React hooks
│   ├── useMtoGeneration.ts # Upload and processing workflow
│   └── useHealth.ts       # Health checking
├── lib/                   # Utility functions and constants
│   ├── cn.ts              # Class name utility (tailwind-merge + clsx)
│   ├── format.ts          # Formatting utilities (bytes, duration, etc.)
│   ├── constants.ts       # Application constants
│   └── env.ts             # Environment variable access
├── types/                 # TypeScript types
│   └── api.ts             # API response/request types (mirroring backend)
└── styles/                # Global styles and CSS
    └── globals.css
```

## Key Architectural Decisions

### 1. **Separation of Concerns**
- **Presentation Layer**: Components handle UI rendering and user interactions
- **Service Layer**: Handles all API communication and data transformation
- **Hooks Layer**: Encapsulates complex state logic and side effects
- **Utilities**: Pure functions for formatting, utilities, and helpers
- **Types**: Single source of truth for API contracts

### 2. **State Management**
- Uses React hooks (`useState`, `useEffect`, `useCallback`) for local state
- Custom hooks encapsulate complex workflows (upload process, polling, etc.)
- No external state management library (Redux/Zustand) needed for this scope
- Loading, error, and success states managed per feature

### 3. **API Integration**
- Thin API layer that maps directly to backend endpoints
- Centralized error handling and transformation
- Automatic retries for transient failures (configurable)
- Timeout handling for long-running AI operations
- Mock mode detection from health endpoint

### 4. **Component Design**
- Atomic design principles: atoms → molecules → organisms → templates → pages
- All components are fully typed with TypeScript
- Props validated with TypeScript interfaces
- Reusable UI primitives (Button, Card, Alert, etc.)
- Accessible by design (semantic HTML, ARIA labels, keyboard navigation)
- Responsive layouts using Tailwind CSS

### 5. **Error Handling**
- Global error boundaries for unexpected errors
- Specific error handling for different API failure modes
- User-friendly error messages (no technical stack traces)
- Retry mechanisms for transient failures
- Validation error display at field level

### 6. **Loading Experience**
- Skeleton loaders for content placeholders
- Progressive loading states (uploading → processing → analyzing → generating)
- Skeletons match the shape of eventual content
- No jarring layout shifts during loading

### 7. **Accessibility**
- Semantic HTML elements (button, form, label, table, etc.)
- Proper ARIA labels and roles
- Keyboard navigable interfaces
- Sufficient color contrast (WCAG AA compliant)
- Focus management for modals and dynamic content
- Screen reader friendly announcements

## Data Flow

1. **User Interaction** → Component State Update
2. **Component** → Custom Hook (e.g., `useMtoGeneration`)
3. **Hook** → Service Layer (e.g., `mtoService.extractMto()`)
4. **Service** → API Client (`apiClient.postForm()`)
5. **API Client** → HTTP Request to Backend
6. **Response** → Service** → Transform/Validate Data
7. **Hook** → Update Component State
8. **Component** → Re-render with New Data

## Styling Approach

- **Tailwind CSS 4** for utility-first styling
- **Custom CSS variables** for theme colors and spacing
- **Responsive design** with mobile-first breakpoints
- **Dark mode** support via CSS variables
- **Consistent spacing** using 4px base unit
- **Typography** using system fonts for performance

## Performance Considerations

- **Code splitting** via Next.js automatic route splitting
- **Image optimization** using Next.js Image component
- **Bundle optimization** through tree-shaking and dead code elimination
- **Memoization** with React.memo, useMemo, useCallback where beneficial
- **Efficient re-renders** through proper dependency arrays
- **Lazy loading** of non-critical components

## Testing Strategy

- **Unit tests** for utilities and pure functions
- **Integration tests** for custom hooks and service layers
- **Component tests** for interactive UI elements
- **E2E tests** for critical user journeys (upload → results → download)
- **Accessibility tests** using axe-core
- **Visual regression tests** for key screens

## Future Extensibility

- **Plugin architecture** for additional export formats (PDF, Excel)
- **WebSocket support** for real-time progress updates
- **Internationalization** (i18n) ready structure
- **Feature flags** for gradual rollouts
- **Analytics** integration points
- **Offline support** via service workers (for progressive web app capabilities)