import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { TooltipProvider } from '@/components/ui/tooltip'
import { Toaster } from '@/components/ui/sonner'
import { AppThemeProvider } from '@/components/AppThemeProvider'
import AppShell from '@/components/AppShell'
import Landing from '@/pages/Landing'
import NewProject from '@/pages/NewProject'
import ProjectHome from '@/pages/ProjectHome'
import RadioPlay from '@/pages/RadioPlay'
import ProjectRun from '@/pages/ProjectRun'
import ProjectRuns from '@/pages/ProjectRuns'
import RunDetail from '@/pages/RunDetail'
import ProjectArtifacts from '@/pages/ProjectArtifacts'
import ArtifactDetail from '@/pages/ArtifactDetail'
import ProjectInbox from '@/pages/ProjectInbox'
import EntityListPage from '@/pages/EntityListPage'
import EntityDetailPage from '@/pages/EntityDetailPage'
import IntentMoodPage from '@/pages/IntentMoodPage'
import SceneWorkspacePage from '@/pages/SceneWorkspacePage'
import ContinuityPage from '@/pages/ContinuityPage'
import ThemeShowcase from '@/pages/ThemeShowcase'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      staleTime: 5_000,
    },
  },
})

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <TooltipProvider>
        <BrowserRouter>
          <AppThemeProvider>
            <div className="min-h-screen bg-background text-foreground">
              <Routes>
                {/* Full-screen routes (no shell) */}
                <Route path="/" element={<Landing />} />
                <Route path="/new" element={<NewProject />} />
                <Route path="/theme" element={<ThemeShowcase />} />

                {/* Project-scoped routes (wrapped in AppShell) */}
                <Route path="/:projectId" element={<AppShell />}>
                  <Route index element={<ProjectHome />} />
                  <Route path="radio-play" element={<RadioPlay />} />

                  {/* Intent & Mood */}
                  <Route path="intent" element={<IntentMoodPage />} />

                  {/* Entity-first navigation */}
                  <Route path="scenes" element={<EntityListPage section="scenes" />} />
                  <Route path="scenes/:entityId" element={<SceneWorkspacePage />} />
                  <Route path="characters" element={<EntityListPage section="characters" />} />
                  <Route path="characters/:entityId" element={<EntityDetailPage section="characters" />} />
                  <Route path="locations" element={<EntityListPage section="locations" />} />
                  <Route path="locations/:entityId" element={<EntityDetailPage section="locations" />} />
                  <Route path="props" element={<EntityListPage section="props" />} />
                  <Route path="props/:entityId" element={<EntityDetailPage section="props" />} />

                  {/* World */}
                  <Route path="world/continuity" element={<ContinuityPage />} />

                  {/* Inbox */}
                  <Route path="inbox" element={<ProjectInbox />} />

                  {/* Advanced: Pipeline & raw artifacts */}
                  <Route path="run" element={<ProjectRun />} />
                  <Route path="run/:runId" element={<ProjectRun />} />
                  <Route path="runs" element={<ProjectRuns />} />
                  <Route path="runs/:runId" element={<RunDetail />} />
                  <Route path="artifacts" element={<ProjectArtifacts />} />
                  <Route path="artifacts/:artifactType/:entityId/:version" element={<ArtifactDetail />} />
                </Route>
              </Routes>
            </div>
            <Toaster richColors position="bottom-right" />
          </AppThemeProvider>
        </BrowserRouter>
      </TooltipProvider>
    </QueryClientProvider>
  )
}
